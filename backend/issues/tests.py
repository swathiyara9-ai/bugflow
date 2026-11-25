"""
Tests for Phase 3.1 (issue CRUD) and Phase 3.2 (assignment + status).

These tests build their own small fixture (users, one project, workflow states)
so they don't depend on the dataset import. Each test method logs in as the
role it needs and hits the API through the test client.
"""

import csv
import io
from datetime import date

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.urls import reverse
from rest_framework import status
from django.test import TestCase
from rest_framework.test import APITestCase

from issues.models import Issue, WorkflowState
from projects.models import Project

User = get_user_model()

PW = "Sup3rSecret!Pass"  # passes Django's password validators


def make_user(email, role, is_active=True):
    return User.objects.create_user(
        email=email,
        password=PW,
        display_name=email.split("@")[0].title(),
        role=role,
        is_active=is_active,
    )


class IssueTestFixture:
    """Shared fixture + helpers for issue endpoint tests (no TestCase base).

    IssueAPITests and the Phase 5.1 audit classes all mix this in, so each
    class only runs its OWN test_ methods (subclassing IssueAPITests would
    re-run all 47 parent tests inside every audit class).
    """

    @classmethod
    def setUpTestData(cls):
        # Workflow states
        cls.st_open = WorkflowState.objects.create(
            state_id="ST-01", state_name="Open", sequence=1, terminal=False
        )
        cls.st_prog = WorkflowState.objects.create(
            state_id="ST-02", state_name="In Progress", sequence=2, terminal=False
        )
        cls.st_test = WorkflowState.objects.create(
            state_id="ST-03", state_name="Testing", sequence=3, terminal=False
        )
        cls.st_res = WorkflowState.objects.create(
            state_id="ST-04", state_name="Resolved", sequence=4, terminal=True
        )
        cls.st_closed = WorkflowState.objects.create(
            state_id="ST-05", state_name="Closed", sequence=5, terminal=True
        )
        # Project
        cls.project = Project.objects.create(
            project_id="PRJ-001",
            project_name="Online Shopping",
            description="desc",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        # Users
        cls.admin = make_user("admin@example.org", "ADMIN")
        cls.pm = make_user("pm@example.org", "PROJECT_MANAGER")
        cls.dev = make_user("dev@example.org", "DEVELOPER")
        cls.dev2 = make_user("dev2@example.org", "DEVELOPER")
        cls.tester = make_user("tester@example.org", "TESTER")
        cls.tester2 = make_user("tester2@example.org", "TESTER")
        cls.inactive_dev = make_user("indev@example.org", "DEVELOPER", is_active=False)

    def login(self, user):
        res = self.client.post(
            reverse("login"), {"email": user.email, "password": PW}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return res

    def valid_payload(self, **over):
        data = {
            "title": "Checkout button broken",
            "description": "Clicking checkout does nothing.",
            "issue_type": "Bug",
            "severity": "High",
            "priority": "P1",
            "project": "PRJ-001",
            "module": "Checkout",
        }
        data.update(over)
        return data

    def make_issue(self, **over):
        """Create an issue directly in the DB (bypassing the API)."""
        fields = dict(
            issue_id=over.pop("issue_id", None) or self._next_local_id(),
            title="Existing issue",
            description="desc",
            issue_type="Bug",
            severity="Low",
            priority="P3",
            status=self.st_open,
            project=self.project,
            created_by=self.tester,
            created_date=date.today(),
            updated_date=date.today(),
        )
        fields.update(over)
        return Issue.objects.create(**fields)

    _local_counter = {"n": 0}

    def _next_local_id(self):
        self._local_counter["n"] += 1
        return f"BUG-9{self._local_counter['n']:04d}"

    # --- status-workflow helpers (used by the Phase 3.2 tests + audit) ---

    def _set_status(self, issue, state):
        Issue.objects.filter(issue_id=issue.issue_id).update(status=state)

    def _status(self, user, issue, new_status):
        self.login(user)
        return self.client.post(
            reverse("issue-status", args=[issue.issue_id]),
            {"status": new_status},
            format="json",
        )


class IssueAPITests(IssueTestFixture, APITestCase):
    """Phase 3.1/3.2 – issue CRUD, assignment and status workflow."""

    # ------------------------------------------------------------------
    # CREATE
    # ------------------------------------------------------------------

    def test_create_as_tester_ok(self):
        self.login(self.tester)
        res = self.client.post(reverse("issue-list-create"), self.valid_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["status"], "Open")            # starts Open
        self.assertEqual(res.data["created_by_name"], "Tester")  # created_by = me
        self.assertEqual(res.data["priority_label"], "Critical")     # P1 -> Critical
        self.assertTrue(res.data["issue_id"].startswith("BUG-"))

    def test_create_as_admin_and_pm_ok(self):
        for user in (self.admin, self.pm):
            self.client.credentials()
            self.login(user)
            res = self.client.post(reverse("issue-list-create"), self.valid_payload(), format="json")
            self.assertEqual(res.status_code, status.HTTP_201_CREATED, user.role)

    def test_create_as_developer_403(self):
        self.login(self.dev)
        res = self.client.post(reverse("issue-list-create"), self.valid_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_without_token_401(self):
        res = self.client.post(reverse("issue-list-create"), self.valid_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_missing_required_field_400(self):
        self.login(self.tester)
        payload = self.valid_payload()
        payload.pop("title")
        res = self.client.post(reverse("issue-list-create"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", res.data)

    def test_create_invalid_choice_400(self):
        self.login(self.tester)
        res = self.client.post(
            reverse("issue-list-create"), self.valid_payload(severity="SuperBad"), format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_id_generation_after_highest(self):
        # If the highest existing id is BUG-00750, the next must be BUG-00751.
        self.make_issue(issue_id="BUG-00750")
        self.login(self.tester)
        res = self.client.post(reverse("issue-list-create"), self.valid_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["issue_id"], "BUG-00751")

    def test_two_creations_get_different_ids(self):
        self.login(self.tester)
        r1 = self.client.post(reverse("issue-list-create"), self.valid_payload(), format="json")
        r2 = self.client.post(reverse("issue-list-create"), self.valid_payload(), format="json")
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)
        self.assertNotEqual(r1.data["issue_id"], r2.data["issue_id"])

    # ------------------------------------------------------------------
    # LIST + RETRIEVE (with developer scoping)
    # ------------------------------------------------------------------

    def test_list_paginated_20(self):
        # Create 25 issues; a page must hold 20.
        for _ in range(25):
            self.make_issue()
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 25)
        self.assertEqual(len(res.data["results"]), 20)

    def test_list_admin_sees_all(self):
        self.make_issue()
        self.make_issue()
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create"))
        self.assertEqual(res.data["count"], 2)

    def test_list_developer_scoped_to_assigned(self):
        # One issue assigned to dev, one assigned to dev2.
        self.make_issue(assigned_to=self.dev)
        self.make_issue(assigned_to=self.dev2)
        self.login(self.dev)
        res = self.client.get(reverse("issue-list-create"))
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["assigned_to_name"], "Dev")

    def test_retrieve_admin_ok(self):
        issue = self.make_issue()
        self.login(self.admin)
        res = self.client.get(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_retrieve_developer_own_ok(self):
        issue = self.make_issue(assigned_to=self.dev)
        self.login(self.dev)
        res = self.client.get(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_retrieve_developer_others_404(self):
        # A developer asking for an issue not assigned to them gets 404.
        issue = self.make_issue(assigned_to=self.dev2)
        self.login(self.dev)
        res = self.client.get(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


    # ------------------------------------------------------------------
    # PATCH (edit details)
    # ------------------------------------------------------------------

    def test_patch_admin_ok_updates_updated_date(self):
        # Start with an old updated_date, then confirm the edit stamps today.
        issue = self.make_issue()
        Issue.objects.filter(issue_id=issue.issue_id).update(updated_date=date(2020, 1, 1))
        self.login(self.admin)
        res = self.client.patch(
            reverse("issue-detail", args=[issue.issue_id]),
            {"title": "New title", "priority": "P1"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["title"], "New title")
        self.assertEqual(res.data["priority"], "P1")
        self.assertEqual(res.data["priority_label"], "Critical")
        # updated_date is stamped to today on edit (was 2020-01-01 before).
        self.assertEqual(res.data["updated_date"], date.today().isoformat())

    def test_patch_pm_ok(self):
        issue = self.make_issue()
        self.login(self.pm)
        res = self.client.patch(
            reverse("issue-detail", args=[issue.issue_id]),
            {"severity": "Critical"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_patch_tester_own_ok(self):
        issue = self.make_issue(created_by=self.tester)
        self.login(self.tester)
        res = self.client.patch(
            reverse("issue-detail", args=[issue.issue_id]),
            {"description": "updated"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_patch_tester_others_403(self):
        # Tester editing an issue created by someone else -> 403.
        issue = self.make_issue(created_by=self.tester2)
        self.login(self.tester)
        res = self.client.patch(
            reverse("issue-detail", args=[issue.issue_id]),
            {"description": "hack"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_developer_403(self):
        issue = self.make_issue(assigned_to=self.dev)
        self.login(self.dev)
        res = self.client.patch(
            reverse("issue-detail", args=[issue.issue_id]),
            {"title": "nope"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_ignores_status_and_assigned_to(self):
        # Client tries to change status and assignee via PATCH -> ignored.
        issue = self.make_issue()
        self.login(self.admin)
        res = self.client.patch(
            reverse("issue-detail", args=[issue.issue_id]),
            {"status": "Closed", "assigned_to": self.dev.user_id, "title": "ok"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "Open")   # unchanged
        issue.refresh_from_db()
        self.assertIsNone(issue.assigned_to)            # unchanged

    # ------------------------------------------------------------------
    # DELETE
    # ------------------------------------------------------------------

    def test_delete_admin_ok(self):
        issue = self.make_issue()
        self.login(self.admin)
        res = self.client.delete(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Issue.objects.filter(issue_id=issue.issue_id).exists())

    def test_delete_pm_ok(self):
        issue = self.make_issue()
        self.login(self.pm)
        res = self.client.delete(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_tester_403(self):
        issue = self.make_issue(created_by=self.tester)
        self.login(self.tester)
        res = self.client.delete(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_developer_403(self):
        issue = self.make_issue(assigned_to=self.dev)
        self.login(self.dev)
        res = self.client.delete(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


    # ------------------------------------------------------------------
    # PHASE 3.2 – ASSIGNMENT
    # ------------------------------------------------------------------

    def test_assign_admin_to_developer_ok(self):
        issue = self.make_issue()
        self.login(self.admin)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["assigned_to_name"], "Dev")

    def test_assign_pm_ok(self):
        issue = self.make_issue()
        self.login(self.pm)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_assign_developer_403(self):
        issue = self.make_issue()
        self.login(self.dev)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_assign_to_non_developer_400(self):
        issue = self.make_issue()
        self.login(self.pm)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.tester.user_id},  # a TESTER, not a developer
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_assign_to_inactive_developer_400(self):
        issue = self.make_issue()
        self.login(self.pm)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.inactive_dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_assign_unassign_with_null_ok(self):
        # First assign, then unassign with null.
        issue = self.make_issue(assigned_to=self.dev)
        self.login(self.pm)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": None},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsNone(res.data["assigned_to"])
        self.assertIsNone(res.data["assigned_to_name"])

    def test_assign_reassign_ok(self):
        # Reassign from one developer to another.
        issue = self.make_issue(assigned_to=self.dev)
        self.login(self.pm)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.dev2.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["assigned_to_name"], "Dev2")

    # --- Closed issues cannot be reassigned (Phase 3.3 bug 8) ---

    def test_assign_closed_issue_400(self):
        # A PM trying to reassign a Closed issue gets 400 with a clear message.
        issue = self.make_issue(assigned_to=self.dev)
        Issue.objects.filter(issue_id=issue.issue_id).update(status=self.st_closed)
        self.login(self.pm)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.dev2.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Closed issues cannot be reassigned", res.data["detail"])

    def test_assign_closed_issue_400_admin(self):
        # Even an ADMIN cannot reassign a Closed issue.
        issue = self.make_issue()
        Issue.objects.filter(issue_id=issue.issue_id).update(status=self.st_closed)
        self.login(self.admin)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unassign_closed_issue_400(self):
        # Unassigning (assigned_to = null) is also blocked on a Closed issue.
        issue = self.make_issue(assigned_to=self.dev)
        Issue.objects.filter(issue_id=issue.issue_id).update(status=self.st_closed)
        self.login(self.pm)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": None},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


    # ------------------------------------------------------------------
    # PHASE 3.2 – STATUS WORKFLOW
    # ------------------------------------------------------------------

    # --- allowed transitions, per role ---

    def test_developer_open_to_in_progress_ok(self):
        issue = self.make_issue(assigned_to=self.dev)  # Open
        res = self._status(self.dev, issue, "In Progress")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "In Progress")

    def test_developer_in_progress_to_testing_ok(self):
        issue = self.make_issue(assigned_to=self.dev)
        self._set_status(issue, self.st_prog)
        res = self._status(self.dev, issue, "Testing")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "Testing")

    def test_tester_testing_to_resolved_ok_sets_resolved_date(self):
        issue = self.make_issue()
        self._set_status(issue, self.st_test)
        res = self._status(self.tester, issue, "Resolved")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "Resolved")
        self.assertEqual(res.data["resolved_date"], date.today().isoformat())

    def test_tester_testing_to_in_progress_400(self):
        # M2.7: workflow is forward-only; Testing -> In Progress was removed.
        issue = self.make_issue()
        self._set_status(issue, self.st_test)
        res = self._status(self.tester, issue, "In Progress")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Invalid transition", str(res.data))
        self.assertIn("Next allowed status: Resolved", str(res.data))
        issue.refresh_from_db()
        self.assertEqual(issue.status.state_name, "Testing")

    def test_pm_resolved_to_closed_ok(self):
        issue = self.make_issue()
        self._set_status(issue, self.st_res)
        res = self._status(self.pm, issue, "Closed")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "Closed")

    # --- invalid transitions (400) ---

    def test_open_to_resolved_400(self):
        issue = self.make_issue()  # Open
        res = self._status(self.pm, issue, "Resolved")  # even PM: not allowed
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_same_status_400(self):
        issue = self.make_issue()  # Open
        res = self._status(self.pm, issue, "Open")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_from_closed_anything_400(self):
        issue = self.make_issue()
        self._set_status(issue, self.st_closed)
        res = self._status(self.pm, issue, "In Progress")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_resolved_to_in_progress_400(self):
        issue = self.make_issue()
        self._set_status(issue, self.st_res)
        res = self._status(self.pm, issue, "In Progress")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_status_name_400(self):
        issue = self.make_issue()
        res = self._status(self.pm, issue, "Banana")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # --- role not allowed (403), but transition itself is valid ---

    def test_developer_testing_to_resolved_403(self):
        # Valid transition (Testing->Resolved) but a developer may not do it.
        issue = self.make_issue(assigned_to=self.dev)
        self._set_status(issue, self.st_test)
        res = self._status(self.dev, issue, "Resolved")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_open_to_in_progress_403(self):
        # Valid transition (Open->In Progress) but a tester may not do it.
        issue = self.make_issue()  # Open
        res = self._status(self.tester, issue, "In Progress")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_developer_others_issue_status_404(self):
        # A developer changing an issue not assigned to them -> 404 (scoped).
        issue = self.make_issue(assigned_to=self.dev2)  # Open, owned by dev2
        res = self._status(self.dev, issue, "In Progress")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


# ==========================================================================
# Phase 4.1 – issue-list filters/search, dashboard summary, reports, CSV
# ==========================================================================


class Phase41Data(APITestCase):
    """
    Shared fixture for every Phase 4.1 test (8 issues, known numbers):

        id          project  status        type             pri  assg   creator  day
        BUG-00001   PRJ-001  Open          Bug              P1   dev    tester   1
        BUG-00002   PRJ-001  In Progress   Bug              P2   dev    tester   2
        BUG-00003   PRJ-001  Testing       Enhancement      P3   dev2   tester2  3
        BUG-00004   PRJ-001  Open          Feature Request  P4   -      pm       4
        BUG-00005   PRJ-002  Resolved      Bug              P2   dev    tester   5
        BUG-00006   PRJ-002  Closed        Support Ticket   P3   dev2   tester2  6
        BUG-00007   PRJ-003  Open          Technical Debt   P1   dev2   tester   7
        BUG-00008   PRJ-003  In Progress   Bug              P2   dev    tester2  8

    Totals: 8 issues – Open 3, In Progress 2, Testing 1, Resolved 1, Closed 1.
    By type: Bug 4, the other four types 1 each.
    PRJ-001 (pm) = 4 issues, PRJ-002 (pm2) = 2, PRJ-003 (no PM) = 2.
    created_date == updated_date == 2024-01-<day>.
    """

    @classmethod
    def setUpTestData(cls):
        cls.st_open = WorkflowState.objects.create(
            state_id="ST-01", state_name="Open", sequence=1, terminal=False
        )
        cls.st_prog = WorkflowState.objects.create(
            state_id="ST-02", state_name="In Progress", sequence=2, terminal=False
        )
        cls.st_test = WorkflowState.objects.create(
            state_id="ST-03", state_name="Testing", sequence=3, terminal=False
        )
        cls.st_res = WorkflowState.objects.create(
            state_id="ST-04", state_name="Resolved", sequence=4, terminal=True
        )
        cls.st_closed = WorkflowState.objects.create(
            state_id="ST-05", state_name="Closed", sequence=5, terminal=True
        )

        cls.admin = make_user("admin41@example.org", "ADMIN")
        cls.pm = make_user("pm41@example.org", "PROJECT_MANAGER")           # manages PRJ-001
        cls.pm2 = make_user("pm2-41@example.org", "PROJECT_MANAGER")        # manages PRJ-002
        cls.pm_empty = make_user("pmempty@example.org", "PROJECT_MANAGER")  # manages nothing
        cls.dev = make_user("dev41@example.org", "DEVELOPER")
        cls.dev2 = make_user("dev2-41@example.org", "DEVELOPER")
        cls.tester = make_user("tester41@example.org", "TESTER")
        cls.tester2 = make_user("tester2-41@example.org", "TESTER")

        cls.p1 = Project.objects.create(
            project_id="PRJ-001", project_name="Payments", description="",
            created_date=date(2024, 1, 1), project_manager=cls.pm,
            lifecycle_status="ACTIVE",
        )
        cls.p2 = Project.objects.create(
            project_id="PRJ-002", project_name="Website", description="",
            created_date=date(2024, 1, 1), project_manager=cls.pm2,
            lifecycle_status="ACTIVE",
        )
        cls.p3 = Project.objects.create(
            project_id="PRJ-003", project_name="Mobile", description="",
            created_date=date(2024, 1, 1), project_manager=None,
            lifecycle_status="ACTIVE",
        )

        states = {
            "Open": cls.st_open, "In Progress": cls.st_prog, "Testing": cls.st_test,
            "Resolved": cls.st_res, "Closed": cls.st_closed,
        }
        projects = {"PRJ-001": cls.p1, "PRJ-002": cls.p2, "PRJ-003": cls.p3}
        users = {
            "dev": cls.dev, "dev2": cls.dev2, "pm": cls.pm,
            "tester": cls.tester, "tester2": cls.tester2, None: None,
        }
        rows = [
            ("BUG-00001", "Payment gateway timeout", "PRJ-001", "Open", "Bug",
             "Critical", "P1", "dev", "tester", 1),
            ("BUG-00002", "Checkout button does nothing", "PRJ-001", "In Progress", "Bug",
             "High", "P2", "dev", "tester", 2),
            ("BUG-00003", "Add dark mode toggle", "PRJ-001", "Testing", "Enhancement",
             "Medium", "P3", "dev2", "tester2", 3),
            ("BUG-00004", "Search results are slow", "PRJ-001", "Open", "Feature Request",
             "Low", "P4", None, "pm", 4),
            ("BUG-00005", "Payment page crashes on save", "PRJ-002", "Resolved", "Bug",
             "High", "P2", "dev", "tester", 5),
            ("BUG-00006", "Contact form rejects valid email", "PRJ-002", "Closed",
             "Support Ticket", "Medium", "P3", "dev2", "tester2", 6),
            ("BUG-00007", "Database index missing", "PRJ-003", "Open", "Technical Debt",
             "Low", "P1", "dev2", "tester", 7),
            ("BUG-00008", "Login fails with space in email", "PRJ-003", "In Progress", "Bug",
             "Critical", "P2", "dev", "tester2", 8),
        ]
        for issue_id, title, project_id, state, itype, severity, priority, assg, creator, day in rows:
            Issue.objects.create(
                issue_id=issue_id, title=title, description="desc",
                issue_type=itype, severity=severity, priority=priority,
                status=states[state], project=projects[project_id],
                assigned_to=users[assg], created_by=users[creator],
                created_date=date(2024, 1, day), updated_date=date(2024, 1, day),
            )

    def login(self, user):
        res = self.client.post(
            reverse("login"), {"email": user.email, "password": PW}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return res



class IssueFilterTests(Phase41Data):
    """Phase 4.1 part 1: ?search=, exact filters and ?ordering= on GET /api/issues/."""

    def count_of(self, user, query=""):
        """Log in as `user` and return the result count for /api/issues/ + query."""
        self.login(user)
        res = self.client.get(reverse("issue-list-create") + query)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        return res.data["count"]

    # --- search (title or issue_id, case-insensitive contains) ---

    def test_search_by_title_is_case_insensitive(self):
        self.assertEqual(self.count_of(self.admin, "?search=payment"), 2)   # 00001, 00005
        self.assertEqual(self.count_of(self.admin, "?search=PAYMENT"), 2)

    def test_search_by_issue_id(self):
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create") + "?search=00003")
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["issue_id"], "BUG-00003")

    def test_search_without_match_returns_empty_list(self):
        self.assertEqual(self.count_of(self.admin, "?search=zzz-nothing"), 0)

    # --- exact filters ---

    def test_filter_project(self):
        self.assertEqual(self.count_of(self.admin, "?project=PRJ-001"), 4)

    def test_filter_issue_type(self):
        self.assertEqual(self.count_of(self.admin, "?issue_type=Bug"), 4)

    def test_filter_status_by_state_name(self):
        self.assertEqual(self.count_of(self.admin, "?status=Open"), 3)
        self.assertEqual(self.count_of(self.admin, "?status=Closed"), 1)

    def test_filter_priority(self):
        self.assertEqual(self.count_of(self.admin, "?priority=P1"), 2)
        self.assertEqual(self.count_of(self.admin, "?priority=P2"), 3)

    def test_filter_severity(self):
        self.assertEqual(self.count_of(self.admin, "?severity=Critical"), 2)  # 00001, 00008

    def test_filter_assigned_to_user_id(self):
        self.assertEqual(self.count_of(self.admin, f"?assigned_to={self.dev.user_id}"), 4)

    def test_filter_created_by_user_id(self):
        self.assertEqual(self.count_of(self.admin, f"?created_by={self.tester.user_id}"), 4)

    def test_filters_combine_with_and(self):
        # PRJ-001 + Open + Bug -> only BUG-00001.
        self.assertEqual(
            self.count_of(self.admin, "?project=PRJ-001&status=Open&issue_type=Bug"), 1
        )
        # PRJ-001 + Resolved -> nothing (AND, not OR).
        self.assertEqual(self.count_of(self.admin, "?project=PRJ-001&status=Resolved"), 0)

    def test_assigned_to_me(self):
        self.assertEqual(self.count_of(self.dev, "?assigned_to=me"), 4)
        self.assertEqual(self.count_of(self.dev2, "?assigned_to=me"), 3)

    def test_created_by_me(self):
        self.assertEqual(self.count_of(self.tester, "?created_by=me"), 4)
        self.assertEqual(self.count_of(self.tester2, "?created_by=me"), 3)

    def test_unknown_values_return_empty_list_not_error(self):
        for query in (
            "?status=Banana", "?project=PRJ-999", "?issue_type=Nope", "?priority=P9",
            "?severity=SkyHigh", "?assigned_to=USR-999", "?created_by=USR-999",
        ):
            with self.subTest(query=query):
                self.assertEqual(self.count_of(self.admin, query), 0)


    # --- ordering ---

    def test_default_ordering_is_newest_first(self):
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create"))
        self.assertEqual(res.data["results"][0]["issue_id"], "BUG-00008")

    def test_ordering_created_date(self):
        self.login(self.admin)
        asc = self.client.get(reverse("issue-list-create") + "?ordering=created_date")
        desc = self.client.get(reverse("issue-list-create") + "?ordering=-created_date")
        self.assertEqual(asc.data["results"][0]["issue_id"], "BUG-00001")
        self.assertEqual(asc.data["results"][-1]["issue_id"], "BUG-00008")
        self.assertEqual(desc.data["results"][0]["issue_id"], "BUG-00008")

    def test_ordering_updated_date(self):
        self.login(self.admin)
        asc = self.client.get(reverse("issue-list-create") + "?ordering=updated_date")
        desc = self.client.get(reverse("issue-list-create") + "?ordering=-updated_date")
        self.assertEqual(asc.data["results"][0]["issue_id"], "BUG-00001")
        self.assertEqual(desc.data["results"][0]["issue_id"], "BUG-00008")

    def test_ordering_priority_ascending(self):
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create") + "?ordering=priority")
        priorities = [row["priority"] for row in res.data["results"]]
        self.assertEqual(priorities, ["P1", "P1", "P2", "P2", "P2", "P3", "P3", "P4"])

    def test_ordering_issue_id(self):
        self.login(self.admin)
        asc = self.client.get(reverse("issue-list-create") + "?ordering=issue_id")
        desc = self.client.get(reverse("issue-list-create") + "?ordering=-issue_id")
        self.assertEqual(asc.data["results"][0]["issue_id"], "BUG-00001")
        self.assertEqual(desc.data["results"][0]["issue_id"], "BUG-00008")

    def test_unknown_ordering_field_falls_back_to_default(self):
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create") + "?ordering=bananas")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["results"][0]["issue_id"], "BUG-00008")

    # --- role scoping still applies on top of the filters ---

    def test_developer_scoping_still_enforced_with_filters(self):
        # Open issues are 00001 (dev), 00004 (unassigned), 00007 (dev2):
        # the developer must only get the one assigned to them.
        self.assertEqual(self.count_of(self.dev, "?status=Open"), 1)
        self.login(self.dev)
        res = self.client.get(reverse("issue-list-create") + "?status=Open")
        self.assertEqual(res.data["results"][0]["issue_id"], "BUG-00001")

    def test_developer_filter_for_someone_elses_issues_is_empty(self):
        self.assertEqual(self.count_of(self.dev, f"?assigned_to={self.dev2.user_id}"), 0)

    def test_developer_search_is_scoped_to_assigned(self):
        # "database" only appears in BUG-00007 (assigned to dev2).
        self.assertEqual(self.count_of(self.dev, "?search=database"), 0)
        self.assertEqual(self.count_of(self.dev2, "?search=database"), 1)



class DashboardSummaryTests(Phase41Data):
    """Phase 4.1 part 2: GET /api/dashboard/summary/ for each role."""

    # The fixture's status breakdown (8 issues) – must appear for every role.
    FIXTURE_BY_STATUS = {"Open": 3, "In Progress": 2, "Testing": 1, "Resolved": 1, "Closed": 1}

    def summary(self, user):
        """Log in as `user` and return the parsed dashboard payload."""
        self.login(user)
        res = self.client.get(reverse("dashboard-summary"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        return res.data

    def test_requires_login_401(self):
        res = self.client.get(reverse("dashboard-summary"))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- ADMIN ---

    def test_admin_numbers(self):
        data = self.summary(self.admin)
        self.assertEqual(data["role"], "ADMIN")
        self.assertEqual(data["total_users"], 8)
        self.assertEqual(data["total_projects"], 3)
        self.assertEqual(data["total_issues"], 8)
        self.assertEqual(data["by_status"], self.FIXTURE_BY_STATUS)

    def test_admin_recent_issues_are_the_5_newest(self):
        data = self.summary(self.admin)
        self.assertEqual(
            [row["issue_id"] for row in data["recent_issues"]],
            ["BUG-00008", "BUG-00007", "BUG-00006", "BUG-00005", "BUG-00004"],
        )
        first = data["recent_issues"][0]
        self.assertEqual(
            set(first),
            {"issue_id", "title", "issue_type", "status", "priority", "priority_label"},
        )
        self.assertEqual(first["priority"], "P2")
        self.assertEqual(first["priority_label"], "High")

    def test_admin_recent_users_are_the_5_highest_ids(self):
        data = self.summary(self.admin)
        self.assertEqual(
            [row["email"] for row in data["recent_users"]],
            [
                "tester2-41@example.org",   # USR-008
                "tester41@example.org",     # USR-007
                "dev2-41@example.org",      # USR-006
                "dev41@example.org",        # USR-005
                "pmempty@example.org",      # USR-004
            ],
        )
        self.assertEqual(
            set(data["recent_users"][0]), {"display_name", "email", "role"}
        )

    # --- PROJECT_MANAGER ---

    def test_pm_numbers_and_project_overview(self):
        data = self.summary(self.pm)
        self.assertEqual(data["role"], "PROJECT_MANAGER")
        self.assertEqual(data["my_projects"], 1)
        self.assertEqual(data["total_issues"], 4)
        self.assertEqual(
            data["by_status"],
            {"Open": 2, "In Progress": 1, "Testing": 1, "Resolved": 0, "Closed": 0},
        )
        self.assertEqual(
            data["project_overview"],
            [{
                "project_id": "PRJ-001", "project_name": "Payments",
                "total_issues": 4, "open": 2, "in_progress": 1,
            }],
        )

    def test_pm_excludes_unmanaged_projects(self):
        # pm2 manages only PRJ-002 (2 issues); PRJ-001/PRJ-003 are invisible.
        data = self.summary(self.pm2)
        self.assertEqual(data["my_projects"], 1)
        self.assertEqual(data["total_issues"], 2)
        self.assertEqual(
            data["by_status"],
            {"Open": 0, "In Progress": 0, "Testing": 0, "Resolved": 1, "Closed": 1},
        )
        self.assertEqual(
            [row["project_id"] for row in data["project_overview"]], ["PRJ-002"]
        )

    def test_pm_with_no_projects_gets_zeros_and_empty_list(self):
        data = self.summary(self.pm_empty)
        self.assertEqual(data["role"], "PROJECT_MANAGER")
        self.assertEqual(data["my_projects"], 0)
        self.assertEqual(data["total_issues"], 0)
        self.assertEqual(
            data["by_status"],
            {"Open": 0, "In Progress": 0, "Testing": 0, "Resolved": 0, "Closed": 0},
        )
        self.assertEqual(data["project_overview"], [])


    # --- DEVELOPER ---

    def test_developer_numbers(self):
        data = self.summary(self.dev)
        self.assertEqual(data["role"], "DEVELOPER")
        self.assertEqual(data["assigned_issues"], 4)
        self.assertEqual(
            data["by_status"],
            {"Open": 1, "In Progress": 2, "Testing": 0, "Resolved": 1, "Closed": 0},
        )
        self.assertEqual(
            [row["issue_id"] for row in data["my_assigned_issues"]],
            ["BUG-00008", "BUG-00005", "BUG-00002", "BUG-00001"],  # newest first
        )
        self.assertEqual(
            set(data["my_assigned_issues"][0]),
            {"issue_id", "title", "priority", "priority_label", "status"},
        )
        self.assertEqual(data["my_assigned_issues"][0]["priority_label"], "High")

    def test_developer_counts_exclude_other_developers_issues(self):
        # dev has 4 assigned issues, dev2 has 3 – the two sets never overlap.
        data_dev = self.summary(self.dev)
        data_dev2 = self.summary(self.dev2)
        self.assertEqual(data_dev["assigned_issues"], 4)
        self.assertEqual(data_dev2["assigned_issues"], 3)
        dev_ids = {row["issue_id"] for row in data_dev["my_assigned_issues"]}
        self.assertTrue(dev_ids.isdisjoint({"BUG-00003", "BUG-00006", "BUG-00007"}))

    # --- TESTER ---

    def test_tester_numbers(self):
        data = self.summary(self.tester)
        self.assertEqual(data["role"], "TESTER")
        self.assertEqual(data["reported_issues"], 4)
        self.assertEqual(
            data["by_status"],
            {"Open": 2, "In Progress": 1, "Testing": 0, "Resolved": 1, "Closed": 0},
        )
        self.assertEqual(
            [row["issue_id"] for row in data["recent_reported_issues"]],
            ["BUG-00007", "BUG-00005", "BUG-00002", "BUG-00001"],  # newest first
        )
        self.assertEqual(
            set(data["recent_reported_issues"][0]),
            {"issue_id", "title", "severity", "status"},
        )
        self.assertEqual(data["recent_reported_issues"][0]["severity"], "Low")

    def test_tester_counts_only_own_reports(self):
        # tester2 reported 3 issues (00003, 00006, 00008) – never the others.
        data = self.summary(self.tester2)
        self.assertEqual(data["reported_issues"], 3)
        self.assertEqual(
            data["by_status"],
            {"Open": 0, "In Progress": 1, "Testing": 1, "Resolved": 0, "Closed": 1},
        )

    # --- all five statuses are always present, in workflow order ---

    def test_all_five_statuses_present_for_every_role(self):
        for user in (self.admin, self.pm, self.dev, self.tester):
            with self.subTest(role=user.role):
                data = self.summary(user)
                self.assertEqual(
                    list(data["by_status"].keys()),
                    ["Open", "In Progress", "Testing", "Resolved", "Closed"],
                )
                for value in data["by_status"].values():
                    self.assertIsInstance(value, int)

    # --- performance: a small FIXED number of queries, not one per issue ---

    def test_dashboard_uses_a_small_fixed_number_of_queries(self):
        # Add 20 more issues; the query count must NOT grow with them.
        for n in range(20):
            Issue.objects.create(
                issue_id=f"BUG-7{n:04d}", title=f"Extra issue {n}", description="d",
                issue_type="Bug", severity="Low", priority="P3",
                status=self.st_open, project=self.p1,
                assigned_to=self.dev, created_by=self.tester,
                created_date=date(2024, 3, 1), updated_date=date(2024, 3, 1),
            )

        self.login(self.admin)
        with self.assertNumQueries(7):          # 1 JWT lookup + 6 aggregates
            res = self.client.get(reverse("dashboard-summary"))
        self.assertEqual(res.data["total_issues"], 28)

        self.login(self.pm)
        with self.assertNumQueries(5):          # 1 JWT lookup + 4 aggregates
            self.client.get(reverse("dashboard-summary"))

        self.login(self.dev)
        with self.assertNumQueries(4):          # 1 JWT lookup + 3 aggregates
            self.client.get(reverse("dashboard-summary"))

        self.login(self.tester)
        with self.assertNumQueries(4):
            self.client.get(reverse("dashboard-summary"))



class IssueReportTests(Phase41Data):
    """Phase 4.1 part 3: GET /api/reports/issue-summary/ (ADMIN and PM only)."""

    def report(self, user, query=""):
        """Log in as `user` and return the parsed report payload."""
        self.login(user)
        res = self.client.get(reverse("report-issue-summary") + query)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        return res.data

    # --- totals and breakdowns (ADMIN) ---

    def test_admin_totals_and_breakdowns(self):
        data = self.report(self.admin)
        self.assertEqual(data["total"], 8)
        self.assertEqual(
            data["by_type"],
            {"Bug": 4, "Feature Request": 1, "Enhancement": 1,
             "Support Ticket": 1, "Technical Debt": 1},
        )
        self.assertEqual(
            data["by_status"],
            {"Open": 3, "In Progress": 2, "Testing": 1, "Resolved": 1, "Closed": 1},
        )

    def test_total_equals_sum_of_by_type_and_by_status(self):
        data = self.report(self.admin)
        self.assertEqual(data["total"], sum(data["by_type"].values()))
        self.assertEqual(data["total"], sum(data["by_status"].values()))

    def test_rows_are_newest_first_with_all_fields(self):
        data = self.report(self.admin)
        self.assertEqual(len(data["rows"]), 8)
        self.assertEqual(data["rows"][0]["issue_id"], "BUG-00008")
        self.assertEqual(data["rows"][-1]["issue_id"], "BUG-00001")
        self.assertEqual(
            set(data["rows"][0]),
            {"issue_id", "title", "issue_type", "priority", "status",
             "assigned_to_name", "created_date"},
        )
        self.assertEqual(data["rows"][0]["created_date"], "2024-01-08")
        self.assertEqual(data["rows"][0]["assigned_to_name"], "Dev41")

    def test_rows_are_capped_at_50_newest(self):
        for n in range(60):
            Issue.objects.create(
                issue_id=f"BUG-8{n:04d}", title=f"Bulk {n}", description="d",
                issue_type="Bug", severity="Low", priority="P3",
                status=self.st_open, project=self.p1, created_by=self.tester,
                created_date=date(2024, 2, 1), updated_date=date(2024, 2, 1),
            )
        data = self.report(self.admin)
        self.assertEqual(data["total"], 68)          # total counts EVERYTHING
        self.assertEqual(len(data["rows"]), 50)       # ...but rows stop at 50
        self.assertEqual(data["rows"][0]["issue_id"], "BUG-80059")  # newest id

    # --- optional ?project= filter ---

    def test_project_filter_admin(self):
        data = self.report(self.admin, "?project=PRJ-002")
        self.assertEqual(data["total"], 2)
        self.assertEqual(
            {row["issue_id"] for row in data["rows"]}, {"BUG-00005", "BUG-00006"}
        )

    def test_project_filter_unknown_project_is_empty(self):
        data = self.report(self.admin, "?project=PRJ-999")
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["rows"], [])
        self.assertEqual(sum(data["by_type"].values()), 0)


    # --- PM scoping (only the projects they manage) ---

    def test_pm_sees_only_managed_project_issues(self):
        data = self.report(self.pm)
        self.assertEqual(data["total"], 4)
        self.assertEqual(
            {row["issue_id"] for row in data["rows"]},
            {"BUG-00001", "BUG-00002", "BUG-00003", "BUG-00004"},
        )
        self.assertEqual(data["total"], sum(data["by_status"].values()))

    def test_pm_project_filter_only_managed_projects(self):
        own = self.report(self.pm, "?project=PRJ-001")
        self.assertEqual(own["total"], 4)

        other = self.report(self.pm, "?project=PRJ-002")   # managed by pm2
        self.assertEqual(other["total"], 0)
        self.assertEqual(other["rows"], [])
        self.assertEqual(
            other["by_type"],
            {"Bug": 0, "Feature Request": 0, "Enhancement": 0,
             "Support Ticket": 0, "Technical Debt": 0},
        )

    def test_pm_without_projects_gets_an_empty_report(self):
        data = self.report(self.pm_empty)
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["rows"], [])
        self.assertEqual(
            data["by_status"],
            {"Open": 0, "In Progress": 0, "Testing": 0, "Resolved": 0, "Closed": 0},
        )

    # --- permissions ---

    def test_developer_gets_403(self):
        self.login(self.dev)
        res = self.client.get(reverse("report-issue-summary"))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_gets_403(self):
        self.login(self.tester)
        res = self.client.get(reverse("report-issue-summary"))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_developer_gets_403_on_csv_export(self):
        self.login(self.dev)
        res = self.client.get(reverse("report-issue-summary-export"))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_requires_login_401(self):
        res = self.client.get(reverse("report-issue-summary"))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)



class ReportCSVTests(Phase41Data):
    """Phase 4.1 part 3b: GET /api/reports/issue-summary/export/ (CSV download)."""

    def export(self, user, query=""):
        """Log in as `user` and GET the CSV export."""
        self.login(user)
        return self.client.get(reverse("report-issue-summary-export") + query)

    @staticmethod
    def table_of(response):
        """Parse the CSV body into a list of rows (list of cells)."""
        return list(csv.reader(io.StringIO(response.content.decode())))

    def test_csv_header_and_row_count(self):
        res = self.export(self.admin)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res["Content-Type"].startswith("text/csv"))
        self.assertIn("attachment", res["Content-Disposition"])
        self.assertIn(".csv", res["Content-Disposition"])

        table = self.table_of(res)
        self.assertEqual(table[0], [
            "issue_id", "title", "issue_type", "priority", "status",
            "assigned_to_name", "created_date",
        ])
        self.assertEqual(len(table), 9)              # header + 8 data rows
        self.assertEqual(table[1][0], "BUG-00008")   # newest first
        self.assertEqual(table[1][4], "In Progress")
        self.assertEqual(table[-1][0], "BUG-00001")  # oldest last

    def test_csv_returns_all_matching_rows_for_pm(self):
        res = self.export(self.pm)
        table = self.table_of(res)
        self.assertEqual(len(table), 5)              # header + 4 (PRJ-001 only)
        self.assertEqual(
            {row[0] for row in table[1:]},
            {"BUG-00001", "BUG-00002", "BUG-00003", "BUG-00004"},
        )

    def test_csv_project_filter(self):
        res = self.export(self.admin, "?project=PRJ-002")
        table = self.table_of(res)
        self.assertEqual(len(table), 3)              # header + 2 rows
        self.assertEqual({row[0] for row in table[1:]}, {"BUG-00005", "BUG-00006"})

    def test_csv_injection_cells_are_prefixed_with_quote(self):
        # Titles a spreadsheet would treat as FORMULAS: =, +, - and @.
        markers = ("=SUM(A1)", "+7551234", "-rm -rf", "@cmd")
        for n, marker in enumerate(markers, start=1):
            Issue.objects.create(
                issue_id=f"BUG-9{n:04d}", title=marker, description="d",
                issue_type="Bug", severity="Low", priority="P3",
                status=self.st_open, project=self.p1, created_by=self.tester,
                created_date=date(2024, 1, 10 + n), updated_date=date(2024, 1, 10 + n),
            )

        res = self.export(self.admin)
        titles = {row[0]: row[1] for row in self.table_of(res)[1:]}
        for n, marker in enumerate(markers, start=1):
            with self.subTest(marker=marker):
                self.assertEqual(titles[f"BUG-9{n:04d}"], "'" + marker)


# ==========================================================================
# Phase 5.1 – test-coverage audit additions (no app code changed).
# ==========================================================================


class IssueAuditTests(IssueTestFixture, APITestCase):
    """ISS-08, ROLE-16-setup, SEC-01, SEC-04, SEC-05 – small API gap-fillers."""

    def test_create_ignores_client_sent_status_and_starts_open(self):
        # ISS-08: sending status="Closed" must still create an Open issue.
        self.login(self.tester)
        payload = self.valid_payload(status="Closed")
        res = self.client.post(reverse("issue-list-create"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["status"], "Open")
        issue = Issue.objects.get(issue_id=res.data["issue_id"])
        self.assertEqual(issue.status.state_name, "Open")

    def test_delete_missing_issue_404(self):
        # ISS-18 (DELETE variant): deleting a missing id is 404, not 500.
        self.login(self.admin)
        res = self.client.delete(reverse("issue-detail", args=["BUG-99999"]))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_tester_assign_gets_403(self):
        # ROLE-09 (tester half): a tester calling /assign/ gets 403.
        issue = self.make_issue()
        self.login(self.tester)
        res = self.client.post(
            reverse("issue-assign", args=[issue.issue_id]),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_issue_detail_never_exposes_password(self):
        # SEC-01 (issue half): assignee/creator blocks carry names, never passwords.
        issue = self.make_issue(assigned_to=self.dev)
        self.login(self.admin)
        res = self.client.get(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertNotIn("password", res.data)
        for key, value in res.data.items():
            if isinstance(value, dict):
                self.assertNotIn("password", value, f"nested '{key}' leaks a password")

    def test_search_with_sql_injection_text_is_safe(self):
        # SEC-04: a hostile ?search= is just a string – 200 with a list, never 500.
        self.make_issue(title="Payment fails on checkout")
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create") + "?search=' OR 1=1 --")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("count", res.data)
        self.assertIn("results", res.data)

    def test_script_in_title_is_stored_as_plain_text(self):
        # SEC-05 (API half): a script-looking title is stored and returned
        # unchanged as data; there is no execution at the API layer.
        # (The browser proves "no popup" – see the MANUAL list in test-results.)
        self.login(self.tester)
        payload = self.valid_payload(title="<script>alert(1)</script>")
        res = self.client.post(reverse("issue-list-create"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["title"], "<script>alert(1)</script>")
        self.login(self.admin)
        detail = self.client.get(reverse("issue-detail", args=[res.data["issue_id"]]))
        self.assertEqual(detail.data["title"], "<script>alert(1)</script>")


class IssueWorkflowAuditTests(IssueTestFixture, APITestCase):
    """STAT-13(admin half), STAT-14, STAT-16, STAT-17-name, STAT-19-admin."""

    def test_admin_resolved_to_closed_ok(self):
        # STAT-13 also holds for an ADMIN (PM is covered by test_pm_resolved_to_closed_ok).
        issue = self.make_issue()
        self._set_status(issue, self.st_res)
        res = self._status(self.admin, issue, "Closed")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "Closed")

    def test_developer_and_tester_cannot_close_issues(self):
        # STAT-14: Resolved -> Closed is ADMIN/PM only; both others get 403.
        for user in (self.dev, self.tester):
            self.client.credentials()
            issue = self.make_issue(assigned_to=self.dev)
            self._set_status(issue, self.st_res)
            res = self._status(user, issue, "Closed")
            self.assertEqual(
                res.status_code, status.HTTP_403_FORBIDDEN, f"{user.role} must not close"
            )

    def test_open_to_closed_400(self):
        # STAT-16: even an ADMIN cannot jump Open -> Closed.
        issue = self.make_issue()  # Open
        res = self._status(self.admin, issue, "Closed")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_closed_to_open_400(self):
        # STAT-17: Closed is final – Closed -> Open is 400 with a clear message.
        issue = self.make_issue()
        self._set_status(issue, self.st_closed)
        res = self._status(self.admin, issue, "Open")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("detail", res.data)


# ==========================================================================
# M2.1 - priority P1-P4, affected module, filters
# ==========================================================================


class IssueM21Tests(IssueTestFixture, APITestCase):
    def test_priority_values_accepted_and_invalid_rejected(self):
        self.login(self.tester)
        for p in ("P1", "P2", "P3", "P4"):
            res = self.client.post(
                reverse("issue-list-create"),
                self.valid_payload(priority=p),
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED, p)
            self.assertEqual(res.data["priority"], p)
        for p in ("P0", "P5"):
            res = self.client.post(
                reverse("issue-list-create"),
                self.valid_payload(priority=p),
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST, p)

    def test_priority_labels_and_meaning_in_serializer(self):
        issue = self.make_issue(priority="P2", component="Checkout")
        self.login(self.admin)
        res = self.client.get(reverse("issue-detail", args=[issue.issue_id]))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["priority_label"], "High")
        self.assertEqual(res.data["priority_meaning"], "Fix soon")

    def test_module_required_on_create(self):
        self.login(self.tester)
        payload = self.valid_payload()
        payload.pop("module", None)
        payload.pop("component", None)
        res = self.client.post(reverse("issue-list-create"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        payload2 = self.valid_payload(module="")
        res2 = self.client.post(reverse("issue-list-create"), payload2, format="json")
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)

    def test_module_alias_read_write(self):
        self.login(self.tester)
        res = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(module="Auth", component="Ignored"),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["module"], "Auth")
        self.assertEqual(res.data["component"], "Auth")

    def test_module_trimmed_and_max_length(self):
        self.login(self.tester)
        res = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(module="  Checkout  "),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["module"], "Checkout")
        res2 = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(module="A" * 101),
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)

    def test_module_filter_case_insensitive_contains(self):
        self.make_issue(component="Checkout API")
        self.make_issue(component="Auth")
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create") + "?module=check")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        names = [r["component"] for r in res.data["results"]]
        self.assertTrue(all("checkout" in (n or "").lower() for n in names))
        self.assertEqual(len(names), 1)

    def test_modules_endpoint_sorted_distinct(self):
        self.make_issue(component="Zeta")
        self.make_issue(component="Alpha")
        self.make_issue(component="Alpha")
        self.login(self.admin)
        res = self.client.get(reverse("issue-modules"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, ["Alpha", "Zeta"])

    def test_modules_endpoint_scoping(self):
        self.make_issue(component="SecretMod", assigned_to=self.dev)
        self.make_issue(component="HiddenMod", assigned_to=self.dev2)
        self.login(self.dev)
        res = self.client.get(reverse("issue-modules"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, ["SecretMod"])

    def test_environment_validation(self):
        self.login(self.tester)
        res = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(environment="Mars"),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        res2 = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(environment="QA"),
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res2.data["environment"], "QA")

    def test_business_impact_validation(self):
        self.login(self.tester)
        res = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(business_impact="Huge"),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        res2 = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(business_impact="High"),
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res2.data["business_impact"], "High")

class PriorityDataMigrationTests(TestCase):
    def _migrate(self, target):
        executor = MigrationExecutor(connection)
        executor.migrate(target)

    def test_forward_and_reverse(self):
        self._migrate([("issues", "0002_alter_issue_created_date_alter_issue_updated_date")])
        try:
            from accounts.models import User
            from issues.models import Issue, WorkflowState
            from projects.models import Project

            ws = WorkflowState.objects.create(
                state_id="ST-01", state_name="Open", sequence=1, terminal=False
            )
            proj = Project.objects.create(
                project_id="PRJ-001", project_name="P", description="",
                created_date=date(2024, 1, 1), lifecycle_status="ACTIVE",
            )
            user = User.objects.create_user(
                email="mig@example.org", password=PW, display_name="Mig",
                role="TESTER",
            )
            for p in ("P0", "P1", "P2", "P3"):
                Issue.objects.create(
                    issue_id=f"BUG-{p}", title="t", description="d",
                    issue_type="Bug", severity="Low", priority=p,
                    status=ws, project=proj, created_by=user,
                    created_date=date.today(), updated_date=date.today(),
                )

            self._migrate([("issues", "0003_alter_issue_environment_alter_issue_priority")])
            Issue = apps.get_model("issues", "Issue")
            self.assertEqual(Issue.objects.filter(priority="P1").count(), 1)
            self.assertEqual(Issue.objects.filter(priority="P2").count(), 1)
            self.assertEqual(Issue.objects.filter(priority="P3").count(), 1)
            self.assertEqual(Issue.objects.filter(priority="P4").count(), 1)
            self.assertEqual(Issue.objects.filter(priority="P0").count(), 0)

            self._migrate([("issues", "0002_alter_issue_created_date_alter_issue_updated_date")])
            Issue = apps.get_model("issues", "Issue")
            for p in ("P0", "P1", "P2", "P3"):
                self.assertEqual(Issue.objects.filter(priority=p).count(), 1)
            self.assertEqual(Issue.objects.filter(priority="P4").count(), 0)
        finally:
            self._migrate([("issues", "0003_alter_issue_environment_alter_issue_priority")])


# ==========================================================================
# M3.1 - Latency guard, issue ID format, role scoping
# ==========================================================================

class IssueM31Tests(IssueTestFixture, APITestCase):
    """Phase 3.1 audit tests: latency, issue_id format, role scoping."""

    def test_issue_id_format(self):
        # BUG-xxxxx format with 5-digit zero-padded number
        self.login(self.admin)
        res = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(priority="P1"),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        issue_id = res.data["issue_id"]
        self.assertTrue(
            issue_id.startswith("BUG-"),
            f"Issue ID {issue_id} must start with BUG-",
        )
        # Verify it's 5 digits after BUG-
        number_part = issue_id.split("-")[1]
        self.assertTrue(
            number_part.isdigit() and len(number_part) == 5,
            f"Issue ID {issue_id} must have exactly 5 digits after BUG-",
        )

    def test_list_uses_select_related(self):
        # Verify the list endpoint uses select_related by checking query count
        from django.test.utils import CaptureQueriesContext
        from django.db import connection
        self.make_issue()
        self.login(self.admin)
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(reverse("issue-list-create"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Should be efficient (auth + count + select_related query <= 5 queries)
        self.assertLessEqual(len(ctx.captured_queries), 5)

    def test_developer_list_scoped_to_assigned(self):
        # DEVELOPER should only see issues assigned to them
        self.login(self.dev)
        # Create an issue assigned to dev2
        issue_other = self.make_issue(assigned_to=self.dev2)
        # Create an issue assigned to dev
        issue_mine = self.make_issue(assigned_to=self.dev)
        res = self.client.get(reverse("issue-list-create"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data
        # Count issues returned for developer
        returned_ids = [row["issue_id"] for row in data["results"]]
        # dev's own issues should appear
        self.assertIn(issue_mine.issue_id, returned_ids)
        # dev should NOT see dev2's issues
        self.assertNotIn(issue_other.issue_id, returned_ids)

    def test_tester_list_all_issues(self):
        # TESTER should see all issues (not just assigned)
        self.make_issue()
        self.login(self.tester)
        res = self.client.get(reverse("issue-list-create"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res.data["results"]), 1)

    def test_pm_list_all_issues(self):
        # PROJECT_MANAGER should see all issues
        self.make_issue()
        self.login(self.pm)
        res = self.client.get(reverse("issue-list-create"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res.data["results"]), 1)

    def test_admin_list_all_issues(self):
        # ADMIN should see all issues
        self.make_issue()
        self.login(self.admin)
        res = self.client.get(reverse("issue-list-create"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res.data["results"]), 1)

    def test_create_issue_missing_required_fields(self):
        # Create issue without required fields should fail
        self.login(self.tester)
        payload = {
            "title": "Incomplete issue",
            # missing description, issue_type, severity, priority, project
        }
        res = self.client.post(reverse("issue-list-create"), payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_issue_unauthenticated(self):
        # Unauthenticated create should fail
        res = self.client.post(
            reverse("issue-list-create"),
            self.valid_payload(),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class IssueM31LatencyTests(IssueTestFixture, APITestCase):
    """Latency guard tests using assertNumQueries to ensure efficient queries."""

    def test_list_query_count_under_load(self):
        # Create 750 issues to simulate real dataset size
        self._create_750_issues()
        # Login as admin and check query count
        from django.test.utils import CaptureQueriesContext
        from django.db import connection
        self.login(self.admin)
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(reverse("issue-list-create"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertLessEqual(len(ctx.captured_queries), 50)

    def _create_750_issues(self):
        # Create 750 issues efficiently in bulk
        issues = [
            Issue(
                issue_id=f"BUG-L{i+1:05d}",
                title=f"Test issue {i+1}",
                description=f"Description for issue {i+1}",
                issue_type="Bug",
                severity="Medium",
                priority="P1",
                status=self.st_open,
                project=self.project,
                created_by=self.admin,
                created_date=date.today(),
                updated_date=date.today(),
            )
            for i in range(750)
        ]
        Issue.objects.bulk_create(issues, ignore_conflicts=True)

# ==========================================================================
# M3.2 - Reporting API, role scoping, assignment, status transition tests
# ==========================================================================

class ReportingEndpointM32Tests(IssueTestFixture, APITestCase):
    """M3.2: Test reporting endpoints - issue summary with project filter."""

    def test_report_issue_summary_structure_admin(self):
        """ADMIN can access issue summary report and gets required structure."""
        self.make_issue(project=self.project)
        self.login(self.admin)
        res = self.client.get(reverse("report-issue-summary"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data
        self.assertIn("total", data)
        self.assertIn("by_type", data)
        self.assertIn("by_status", data)
        self.assertIn("rows", data)
        # All 5 statuses present
        for st in ["Open", "In Progress", "Testing", "Resolved", "Closed"]:
            self.assertIn(st, data["by_status"])
        # All 5 issue types present
        for it in ["Bug", "Feature Request", "Enhancement", "Support Ticket", "Technical Debt"]:
            self.assertIn(it, data["by_type"])
        # Check rows structure
        self.assertGreaterEqual(len(data["rows"]), 1)
        first_row = data["rows"][0]
        for field in ["issue_id", "title", "issue_type", "priority", "status", "assigned_to_name", "created_date"]:
            self.assertIn(field, first_row)

    def test_report_issue_summary_pm_scoped(self):
        """PROJECT_MANAGER can access issue summary report scoped to managed projects."""
        # self.project is managed by self.pm
        self.project.project_manager = self.pm
        self.project.save()
        self.make_issue(project=self.project, title="PM Managed Issue")

        # Create an unmanaged project
        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Other Project",
            description="Other",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
            project_manager=self.admin,
        )
        self.make_issue(project=other_proj, title="Other Issue")

        self.login(self.pm)
        res = self.client.get(reverse("report-issue-summary"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # PM should only see issues for managed project
        titles = [r["title"] for r in res.data["rows"]]
        self.assertIn("PM Managed Issue", titles)
        self.assertNotIn("Other Issue", titles)

    def test_report_issue_summary_project_filter(self):
        """ADMIN can filter issue summary report by project ID."""
        self.make_issue(project=self.project, title="Project 1 Issue")
        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Second Project",
            description="Second",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.make_issue(project=other_proj, title="Project 2 Issue")

        self.login(self.admin)
        res = self.client.get(
            reverse("report-issue-summary"),
            {"project": "PRJ-001"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = [r["title"] for r in res.data["rows"]]
        self.assertIn("Project 1 Issue", titles)
        self.assertNotIn("Project 2 Issue", titles)

    def test_report_issue_summary_pm_unmanaged_project_empty(self):
        """PM filtering by an unmanaged project returns empty report."""
        self.project.project_manager = self.admin  # unmanaged by self.pm
        self.project.save()
        self.make_issue(project=self.project)

        self.login(self.pm)
        res = self.client.get(
            reverse("report-issue-summary"),
            {"project": self.project.project_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["total"], 0)
        self.assertEqual(len(res.data["rows"]), 0)


class ReportingCSVExportM32Tests(IssueTestFixture, APITestCase):
    """M3.2: Test CSV export format, headers, content, and injection protection."""

    def test_export_csv_admin_success(self):
        """ADMIN can download issue summary as CSV."""
        self.make_issue(project=self.project, title="CSV Test Issue")
        self.login(self.admin)
        res = self.client.get(reverse("report-issue-summary-export"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", res["Content-Type"])
        self.assertIn("Content-Disposition", res.headers)
        self.assertIn('attachment; filename="bugflow-issue-summary.csv"', res.headers["Content-Disposition"])

        # Parse CSV
        content = res.content.decode("utf-8")
        reader = csv.reader(io.StringIO(content))
        rows = list(reader)
        self.assertGreaterEqual(len(rows), 2)  # header + at least 1 data row
        expected_header = ["issue_id", "title", "issue_type", "priority", "status", "assigned_to_name", "created_date"]
        self.assertEqual(rows[0], expected_header)
        titles = [r[1] for r in rows[1:]]
        self.assertIn("CSV Test Issue", titles)

    def test_export_csv_pm_scoped(self):
        """PROJECT_MANAGER can download CSV scoped to managed projects."""
        self.project.project_manager = self.pm
        self.project.save()
        self.make_issue(project=self.project, title="PM CSV Issue")

        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Other Project",
            description="Other",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
            project_manager=self.admin,
        )
        self.make_issue(project=other_proj, title="Other CSV Issue")

        self.login(self.pm)
        res = self.client.get(reverse("report-issue-summary-export"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", res["Content-Type"])

        content = res.content.decode("utf-8")
        reader = csv.reader(io.StringIO(content))
        rows = list(reader)
        titles = [r[1] for r in rows[1:]]
        self.assertIn("PM CSV Issue", titles)
        self.assertNotIn("Other CSV Issue", titles)

    def test_export_csv_project_filter(self):
        """CSV export filters by project ID."""
        self.make_issue(project=self.project, title="Filter Project 1")
        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Second Project",
            description="Second",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.make_issue(project=other_proj, title="Filter Project 2")

        self.login(self.admin)
        res = self.client.get(
            reverse("report-issue-summary-export"),
            {"project": "PRJ-001"},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        content = res.content.decode("utf-8")
        reader = csv.reader(io.StringIO(content))
        rows = list(reader)
        titles = [r[1] for r in rows[1:]]
        self.assertIn("Filter Project 1", titles)
        self.assertNotIn("Filter Project 2", titles)

    def test_export_csv_injection_protection(self):
        """CSV export prefixes formula characters (=, +, -, @) with a single quote."""
        self.make_issue(project=self.project, title="=cmd|' /C calc'!A0")
        self.login(self.admin)
        res = self.client.get(reverse("report-issue-summary-export"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        content = res.content.decode("utf-8")
        reader = csv.reader(io.StringIO(content))
        rows = list(reader)
        titles = [r[1] for r in rows[1:]]
        # Should be prefixed with a single quote
        self.assertIn("'=cmd|' /C calc'!A0", titles)


class ReportingRoleScopingM32Tests(IssueTestFixture, APITestCase):
    """M3.2: Test role-based access control for reports."""

    def test_developer_report_summary_403(self):
        """DEVELOPER cannot access issue summary report."""
        self.login(self.dev)
        res = self.client.get(reverse("report-issue-summary"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_developer_report_export_403(self):
        """DEVELOPER cannot export issue summary CSV."""
        self.login(self.dev)
        res = self.client.get(reverse("report-issue-summary-export"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_report_summary_403(self):
        """TESTER cannot access issue summary report."""
        self.login(self.tester)
        res = self.client.get(reverse("report-issue-summary"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_report_export_403(self):
        """TESTER cannot export issue summary CSV."""
        self.login(self.tester)
        res = self.client.get(reverse("report-issue-summary-export"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_report_summary_401(self):
        """Unauthenticated request to report summary returns 401."""
        res = self.client.get(reverse("report-issue-summary"), format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_report_export_401(self):
        """Unauthenticated request to report export returns 401."""
        res = self.client.get(reverse("report-issue-summary-export"), format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AssignmentAndStatusM32Tests(IssueTestFixture, APITestCase):
    """M3.2: Test assignment and status-update endpoints with role rules."""

    def test_admin_assign_issue_to_developer(self):
        """ADMIN can assign any issue to an active developer."""
        issue = self.make_issue(assigned_to=None)
        self.login(self.admin)
        res = self.client.post(
            reverse("issue-assign", kwargs={"issue_id": issue.issue_id}),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["assigned_to"], self.dev.user_id)
        issue.refresh_from_db()
        self.assertEqual(issue.assigned_to, self.dev)

    def test_pm_assign_issue_to_developer(self):
        """PROJECT_MANAGER can assign issues to an active developer."""
        issue = self.make_issue(project=self.project, assigned_to=None)
        self.login(self.pm)
        res = self.client.post(
            reverse("issue-assign", kwargs={"issue_id": issue.issue_id}),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["assigned_to"], self.dev.user_id)

    def test_developer_cannot_assign_issue_403(self):
        """DEVELOPER cannot assign issues."""
        issue = self.make_issue(assigned_to=self.dev)
        self.login(self.dev)
        res = self.client.post(
            reverse("issue-assign", kwargs={"issue_id": issue.issue_id}),
            {"assigned_to": self.dev2.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_cannot_assign_issue_403(self):
        """TESTER cannot assign issues."""
        issue = self.make_issue(assigned_to=None)
        self.login(self.tester)
        res = self.client.post(
            reverse("issue-assign", kwargs={"issue_id": issue.issue_id}),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_assign_to_non_developer_400(self):
        """Assigning an issue to a non-developer returns 400."""
        issue = self.make_issue(assigned_to=None)
        self.login(self.admin)
        res = self.client.post(
            reverse("issue-assign", kwargs={"issue_id": issue.issue_id}),
            {"assigned_to": self.tester.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("developer", str(res.data).lower())

    def test_assign_closed_issue_400(self):
        """Closed issues cannot be reassigned - returns 400."""
        issue = self.make_issue(status=self.st_closed)
        self.login(self.admin)
        res = self.client.post(
            reverse("issue-assign", kwargs={"issue_id": issue.issue_id}),
            {"assigned_to": self.dev.user_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Closed issues cannot be reassigned", str(res.data))

    def test_unassign_developer_success(self):
        """Setting assigned_to to null unassigns the issue."""
        issue = self.make_issue(assigned_to=self.dev)
        self.login(self.admin)
        res = self.client.post(
            reverse("issue-assign", kwargs={"issue_id": issue.issue_id}),
            {"assigned_to": None},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsNone(res.data["assigned_to"])
        issue.refresh_from_db()
        self.assertIsNone(issue.assigned_to)

    def test_valid_status_transition_dev(self):
        """DEVELOPER can move own assigned issue Open -> In Progress."""
        issue = self.make_issue(assigned_to=self.dev, status=self.st_open)
        self.login(self.dev)
        res = self.client.post(
            reverse("issue-status", kwargs={"issue_id": issue.issue_id}),
            {"status": "In Progress"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "In Progress")

    def test_invalid_status_transition_dev_400(self):
        """DEVELOPER cannot move Open -> Testing (skipping In Progress)."""
        issue = self.make_issue(assigned_to=self.dev, status=self.st_open)
        self.login(self.dev)
        res = self.client.post(
            reverse("issue-status", kwargs={"issue_id": issue.issue_id}),
            {"status": "Testing"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Invalid transition", str(res.data))

    def test_invalid_status_transition_closed_to_open_400(self):
        """Closed issues cannot be moved back to Open (forward-only workflow)."""
        issue = self.make_issue(status=self.st_closed)
        self.login(self.admin)
        res = self.client.post(
            reverse("issue-status", kwargs={"issue_id": issue.issue_id}),
            {"status": "Open"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("There is no next status", str(res.data))

    def test_dev_cannot_change_unassigned_issue_status_404(self):
        """DEVELOPER changing status of issue assigned to another dev gets 404."""
        issue = self.make_issue(assigned_to=self.dev2, status=self.st_open)
        self.login(self.dev)
        res = self.client.post(
            reverse("issue-status", kwargs={"issue_id": issue.issue_id}),
            {"status": "In Progress"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_tester_cannot_move_open_to_in_progress_403(self):
        """TESTER cannot move an issue Open -> In Progress."""
        issue = self.make_issue(status=self.st_open)
        self.login(self.tester)
        res = self.client.post(
            reverse("issue-status", kwargs={"issue_id": issue.issue_id}),
            {"status": "In Progress"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

# ==========================================================================
# M3.3 - Project Analytics & Software Quality Monitoring Tests
# ==========================================================================

class AnalyticsDefectDensityTests(IssueTestFixture, APITestCase):
    """M3.3: Test defect density endpoint (by_project, by_module, total_issues, total_modules)."""

    def test_defect_density_admin_structure(self):
        """ADMIN can access defect density with full structure and database aggregations."""
        self.make_issue(project=self.project, component="Auth")
        self.make_issue(project=self.project, component="Billing")
        self.login(self.admin)

        res = self.client.get(reverse("analytics-defect-density"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        self.assertIn("by_project", data)
        self.assertIn("by_module", data)
        self.assertIn("total_issues", data)
        self.assertIn("total_modules", data)

        self.assertGreaterEqual(len(data["by_project"]), 1)
        proj_row = data["by_project"][0]
        for key in ["project_id", "project_name", "issue_count", "module_count", "density"]:
            self.assertIn(key, proj_row)

        self.assertGreaterEqual(len(data["by_module"]), 1)
        mod_row = data["by_module"][0]
        for key in ["project_id", "module", "issue_count"]:
            self.assertIn(key, mod_row)

        self.assertGreaterEqual(data["total_issues"], 2)
        self.assertGreaterEqual(data["total_modules"], 2)

    def test_defect_density_pm_scoped(self):
        """PROJECT_MANAGER only sees defect density for projects they manage."""
        self.project.project_manager = self.pm
        self.project.save()
        self.make_issue(project=self.project, component="PMModule")

        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Other Project",
            description="Other",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
            project_manager=self.admin,
        )
        self.make_issue(project=other_proj, component="OtherModule")

        self.login(self.pm)
        res = self.client.get(reverse("analytics-defect-density"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        proj_ids = [p["project_id"] for p in res.data["by_project"]]
        self.assertIn("PRJ-001", proj_ids)
        self.assertNotIn("PRJ-002", proj_ids)

        modules = [m["module"] for m in res.data["by_module"]]
        self.assertIn("PMModule", modules)
        self.assertNotIn("OtherModule", modules)

    def test_defect_density_project_filter(self):
        """ADMIN can filter defect density by project ID."""
        self.make_issue(project=self.project, component="ModP1")
        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Second Project",
            description="Second",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.make_issue(project=other_proj, component="ModP2")

        self.login(self.admin)
        res = self.client.get(
            reverse("analytics-defect-density"),
            {"project": "PRJ-001"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        proj_ids = [p["project_id"] for p in res.data["by_project"]]
        self.assertEqual(proj_ids, ["PRJ-001"])

        modules = [m["module"] for m in res.data["by_module"]]
        self.assertIn("ModP1", modules)
        self.assertNotIn("ModP2", modules)

    def test_defect_density_db_query_efficiency(self):
        """Defect density uses database aggregation and runs in few queries."""
        from django.test.utils import CaptureQueriesContext
        from django.db import connection

        self.make_issue(project=self.project, component="Mod1")
        self.login(self.admin)

        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(reverse("analytics-defect-density"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Should execute in at most 6 queries (user, projects, modules, counts)
        self.assertLessEqual(len(ctx.captured_queries), 6)


class AnalyticsResolutionTimeTests(IssueTestFixture, APITestCase):
    """M3.3: Test average resolution time (resolved_date - created_date) in days."""

    def test_resolution_time_admin_structure(self):
        """ADMIN can access resolution time report with overall and per-project averages."""
        # Create resolved issue with 5 days difference
        self.make_issue(
            project=self.project,
            created_date=date(2026, 1, 1),
            resolved_date=date(2026, 1, 6),
            status=self.st_res,
        )
        self.login(self.admin)

        res = self.client.get(reverse("analytics-resolution-time"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        self.assertIn("overall_avg_days", data)
        self.assertIn("per_project", data)
        self.assertGreater(data["overall_avg_days"], 0.0)

        self.assertGreaterEqual(len(data["per_project"]), 1)
        first_proj = data["per_project"][0]
        for key in ["project_id", "project_name", "avg_days", "resolved_count"]:
            self.assertIn(key, first_proj)

    def test_resolution_time_pm_scoped(self):
        """PROJECT_MANAGER only sees resolution time for managed projects."""
        self.project.project_manager = self.pm
        self.project.save()
        self.make_issue(
            project=self.project,
            created_date=date(2026, 1, 1),
            resolved_date=date(2026, 1, 4),
            status=self.st_res,
        )

        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Other Project",
            description="Other",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
            project_manager=self.admin,
        )
        self.make_issue(
            project=other_proj,
            created_date=date(2026, 1, 1),
            resolved_date=date(2026, 1, 11),
            status=self.st_res,
        )

        self.login(self.pm)
        res = self.client.get(reverse("analytics-resolution-time"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        proj_ids = [p["project_id"] for p in res.data["per_project"]]
        self.assertIn("PRJ-001", proj_ids)
        self.assertNotIn("PRJ-002", proj_ids)

    def test_resolution_time_project_filter(self):
        """ADMIN can filter resolution time by project ID."""
        self.make_issue(
            project=self.project,
            created_date=date(2026, 1, 1),
            resolved_date=date(2026, 1, 3),
            status=self.st_res,
        )
        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Second Project",
            description="Second",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.make_issue(
            project=other_proj,
            created_date=date(2026, 1, 1),
            resolved_date=date(2026, 1, 9),
            status=self.st_res,
        )

        self.login(self.admin)
        res = self.client.get(
            reverse("analytics-resolution-time"),
            {"project": "PRJ-001"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        proj_ids = [p["project_id"] for p in res.data["per_project"]]
        self.assertEqual(proj_ids, ["PRJ-001"])
        self.assertEqual(res.data["overall_avg_days"], 2.0)

    def test_resolution_time_no_resolved_issues_zero(self):
        """Projects with no resolved issues return 0.0 avg_days."""
        # Unresolved issue
        self.make_issue(project=self.project, status=self.st_open, resolved_date=None)
        self.login(self.admin)

        res = self.client.get(
            reverse("analytics-resolution-time"),
            {"project": "PRJ-001"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["overall_avg_days"], 0.0)
        self.assertEqual(res.data["per_project"][0]["avg_days"], 0.0)
        self.assertEqual(res.data["per_project"][0]["resolved_count"], 0)

    def test_resolution_time_db_query_efficiency(self):
        """Resolution time is aggregated entirely in the database."""
        from django.test.utils import CaptureQueriesContext
        from django.db import connection

        self.make_issue(
            project=self.project,
            created_date=date(2026, 1, 1),
            resolved_date=date(2026, 1, 5),
            status=self.st_res,
        )
        self.login(self.admin)

        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(reverse("analytics-resolution-time"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertLessEqual(len(ctx.captured_queries), 5)


class AnalyticsStatusBreakdownTests(IssueTestFixture, APITestCase):
    """M3.3: Test status breakdown endpoint (open, in_progress, testing, resolved, closed, total)."""

    def test_status_breakdown_admin_all_statuses_present(self):
        """Status breakdown includes all 5 statuses and total count."""
        self.make_issue(project=self.project, status=self.st_open)
        self.make_issue(project=self.project, status=self.st_prog)
        self.login(self.admin)

        res = self.client.get(reverse("analytics-status-breakdown"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        expected_keys = ["open", "in_progress", "testing", "resolved", "closed", "total"]
        for key in expected_keys:
            self.assertIn(key, data)
            self.assertIsInstance(data[key], int)

        calculated_sum = data["open"] + data["in_progress"] + data["testing"] + data["resolved"] + data["closed"]
        self.assertEqual(data["total"], calculated_sum)
        self.assertGreaterEqual(data["open"], 1)
        self.assertGreaterEqual(data["in_progress"], 1)

    def test_status_breakdown_empty_project_all_zero(self):
        """An empty project returns 0 for all 5 statuses and total 0."""
        empty_proj = Project.objects.create(
            project_id="PRJ-EMPTY",
            project_name="Empty Project",
            description="Empty",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.login(self.admin)

        res = self.client.get(
            reverse("analytics-status-breakdown"),
            {"project": empty_proj.project_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        self.assertEqual(data["open"], 0)
        self.assertEqual(data["in_progress"], 0)
        self.assertEqual(data["testing"], 0)
        self.assertEqual(data["resolved"], 0)
        self.assertEqual(data["closed"], 0)
        self.assertEqual(data["total"], 0)

    def test_status_breakdown_pm_scoped(self):
        """PM only sees status breakdown for managed projects."""
        self.project.project_manager = self.pm
        self.project.save()
        self.make_issue(project=self.project, status=self.st_open)

        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Other Project",
            description="Other",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
            project_manager=self.admin,
        )
        self.make_issue(project=other_proj, status=self.st_open)

        self.login(self.pm)
        res = self.client.get(reverse("analytics-status-breakdown"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # PM should only count issues in PRJ-001
        self.assertEqual(res.data["open"], 1)
        self.assertEqual(res.data["total"], 1)

    def test_status_breakdown_project_filter(self):
        """ADMIN can filter status breakdown by project ID."""
        self.make_issue(project=self.project, status=self.st_open)
        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Second Project",
            description="Second",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.make_issue(project=other_proj, status=self.st_open)

        self.login(self.admin)
        res = self.client.get(
            reverse("analytics-status-breakdown"),
            {"project": "PRJ-001"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["total"], 1)


class AnalyticsTrendsTests(IssueTestFixture, APITestCase):
    """M3.3: Test defect trend reports (last 12 months created and resolved)."""

    def test_trends_admin_12_months_present(self):
        """Trends endpoint returns exactly 12 months in chronological order with all months present."""
        self.make_issue(
            project=self.project,
            created_date=date.today(),
            resolved_date=date.today(),
            status=self.st_res,
        )
        self.login(self.admin)

        res = self.client.get(reverse("analytics-trends"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        self.assertIn("created_per_month", data)
        self.assertIn("resolved_per_month", data)

        self.assertEqual(len(data["created_per_month"]), 12)
        self.assertEqual(len(data["resolved_per_month"]), 12)

        # Check structure and chronological order
        created_months = [item["month"] for item in data["created_per_month"]]
        resolved_months = [item["month"] for item in data["resolved_per_month"]]

        self.assertEqual(created_months, sorted(created_months))
        self.assertEqual(resolved_months, sorted(resolved_months))
        self.assertEqual(created_months, resolved_months)

        current_month_str = date.today().strftime("%Y-%m")
        self.assertEqual(created_months[-1], current_month_str)
        self.assertEqual(resolved_months[-1], current_month_str)

        # The issue created today should be counted in the last month
        self.assertGreaterEqual(data["created_per_month"][-1]["count"], 1)
        self.assertGreaterEqual(data["resolved_per_month"][-1]["count"], 1)

    def test_trends_empty_project_12_months_zero(self):
        """When an empty project is filtered, all 12 months are present with count 0."""
        empty_proj = Project.objects.create(
            project_id="PRJ-EMPTY",
            project_name="Empty Project",
            description="Empty",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.login(self.admin)

        res = self.client.get(
            reverse("analytics-trends"),
            {"project": empty_proj.project_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        self.assertEqual(len(data["created_per_month"]), 12)
        self.assertEqual(len(data["resolved_per_month"]), 12)

        for item in data["created_per_month"]:
            self.assertEqual(item["count"], 0)
        for item in data["resolved_per_month"]:
            self.assertEqual(item["count"], 0)

    def test_trends_pm_scoped(self):
        """PM only sees trends for projects they manage."""
        self.project.project_manager = self.pm
        self.project.save()
        self.make_issue(project=self.project, created_date=date.today())

        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Other Project",
            description="Other",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
            project_manager=self.admin,
        )
        self.make_issue(project=other_proj, created_date=date.today())

        self.login(self.pm)
        res = self.client.get(reverse("analytics-trends"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # PM should only see 1 issue for current month
        self.assertEqual(res.data["created_per_month"][-1]["count"], 1)

    def test_trends_project_filter(self):
        """ADMIN can filter trends by project ID."""
        self.make_issue(project=self.project, created_date=date.today())
        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Second Project",
            description="Second",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.make_issue(project=other_proj, created_date=date.today())

        self.login(self.admin)
        res = self.client.get(
            reverse("analytics-trends"),
            {"project": "PRJ-001"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["created_per_month"][-1]["count"], 1)

    def test_trends_db_query_efficiency(self):
        """Trends endpoint uses database TruncMonth/Count and runs in few queries."""
        from django.test.utils import CaptureQueriesContext
        from django.db import connection

        self.make_issue(project=self.project, created_date=date.today())
        self.login(self.admin)

        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(reverse("analytics-trends"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertLessEqual(len(ctx.captured_queries), 5)


class AnalyticsRoleScopingTests(IssueTestFixture, APITestCase):
    """M3.3: Test role-based access control for analytics endpoints (DEVELOPER and TESTER get 403)."""

    def test_developer_defect_density_403(self):
        """DEVELOPER cannot access defect density."""
        self.login(self.dev)
        res = self.client.get(reverse("analytics-defect-density"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_developer_resolution_time_403(self):
        """DEVELOPER cannot access resolution time."""
        self.login(self.dev)
        res = self.client.get(reverse("analytics-resolution-time"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_developer_status_breakdown_403(self):
        """DEVELOPER cannot access status breakdown."""
        self.login(self.dev)
        res = self.client.get(reverse("analytics-status-breakdown"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_developer_trends_403(self):
        """DEVELOPER cannot access trends."""
        self.login(self.dev)
        res = self.client.get(reverse("analytics-trends"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_defect_density_403(self):
        """TESTER cannot access defect density."""
        self.login(self.tester)
        res = self.client.get(reverse("analytics-defect-density"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_resolution_time_403(self):
        """TESTER cannot access resolution time."""
        self.login(self.tester)
        res = self.client.get(reverse("analytics-resolution-time"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_status_breakdown_403(self):
        """TESTER cannot access status breakdown."""
        self.login(self.tester)
        res = self.client.get(reverse("analytics-status-breakdown"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_tester_trends_403(self):
        """TESTER cannot access trends."""
        self.login(self.tester)
        res = self.client.get(reverse("analytics-trends"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_analytics_401(self):
        """Unauthenticated requests to analytics endpoints return 401."""
        for endpoint in [
            "analytics-defect-density",
            "analytics-resolution-time",
            "analytics-status-breakdown",
            "analytics-trends",
        ]:
            res = self.client.get(reverse(endpoint), format="json")
            self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class DashboardAnalyticsM34Tests(IssueTestFixture, APITestCase):
    """M3.4: Test admin dashboard analytics endpoint (GET /api/dashboard/analytics/)."""

    def test_dashboard_analytics_admin_structure(self):
        """ADMIN gets status counts, severity counts, monthly trends, and totals."""
        self.make_issue(
            project=self.project,
            status=self.st_open,
            severity="Critical",
            created_date=date.today(),
        )
        self.make_issue(
            project=self.project,
            status=self.st_res,
            severity="High",
            created_date=date.today(),
            resolved_date=date.today(),
        )
        self.login(self.admin)

        res = self.client.get(reverse("dashboard-analytics"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        # Top-level keys
        for key in ["by_status", "by_severity", "trends", "total_issues", "total_resolved", "total_open"]:
            self.assertIn(key, data)

        # Statuses: all 5 present
        for st in ["Open", "In Progress", "Testing", "Resolved", "Closed"]:
            self.assertIn(st, data["by_status"])
        self.assertEqual(data["by_status"]["Open"], 1)
        self.assertEqual(data["by_status"]["Resolved"], 1)
        self.assertEqual(data["by_status"]["In Progress"], 0)

        # Severities: all 4 present
        for sev in ["Critical", "High", "Medium", "Low"]:
            self.assertIn(sev, data["by_severity"])
        self.assertEqual(data["by_severity"]["Critical"], 1)
        self.assertEqual(data["by_severity"]["High"], 1)
        self.assertEqual(data["by_severity"]["Medium"], 0)
        self.assertEqual(data["by_severity"]["Low"], 0)

        # Trends
        self.assertIn("created_per_month", data["trends"])
        self.assertIn("resolved_per_month", data["trends"])
        self.assertEqual(len(data["trends"]["created_per_month"]), 12)
        self.assertEqual(len(data["trends"]["resolved_per_month"]), 12)

        # Totals
        self.assertEqual(data["total_issues"], 2)
        self.assertEqual(data["total_resolved"], 1)
        self.assertEqual(data["total_open"], 1)

    def test_dashboard_analytics_all_present_rule_when_empty(self):
        """All 5 statuses, 4 severities, and 12 months are guaranteed present with 0 counts."""
        empty_proj = Project.objects.create(
            project_id="PRJ-EMPTY",
            project_name="Empty Project",
            description="Empty",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.login(self.admin)

        res = self.client.get(
            reverse("dashboard-analytics"),
            {"project": empty_proj.project_id},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        self.assertEqual(data["total_issues"], 0)
        self.assertEqual(data["total_resolved"], 0)
        self.assertEqual(data["total_open"], 0)

        for st in ["Open", "In Progress", "Testing", "Resolved", "Closed"]:
            self.assertEqual(data["by_status"][st], 0)

        for sev in ["Critical", "High", "Medium", "Low"]:
            self.assertEqual(data["by_severity"][sev], 0)

        self.assertEqual(len(data["trends"]["created_per_month"]), 12)
        self.assertEqual(len(data["trends"]["resolved_per_month"]), 12)
        for item in data["trends"]["created_per_month"]:
            self.assertEqual(item["count"], 0)
        for item in data["trends"]["resolved_per_month"]:
            self.assertEqual(item["count"], 0)

    def test_dashboard_analytics_pm_scoped(self):
        """PROJECT_MANAGER sees only issues from managed projects."""
        self.project.project_manager = self.pm
        self.project.save()
        self.make_issue(
            project=self.project,
            status=self.st_open,
            severity="Critical",
            created_date=date.today(),
        )

        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Other Project",
            description="Other",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
            project_manager=self.admin,
        )
        self.make_issue(
            project=other_proj,
            status=self.st_open,
            severity="Low",
            created_date=date.today(),
        )

        self.login(self.pm)
        res = self.client.get(reverse("dashboard-analytics"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data

        # PM only sees the issue in self.project
        self.assertEqual(data["total_issues"], 1)
        self.assertEqual(data["total_open"], 1)
        self.assertEqual(data["by_severity"]["Critical"], 1)
        self.assertEqual(data["by_severity"]["Low"], 0)

    def test_dashboard_analytics_project_filter(self):
        """ADMIN can filter dashboard analytics by project ID."""
        self.make_issue(project=self.project, severity="High", created_date=date.today())
        other_proj = Project.objects.create(
            project_id="PRJ-002",
            project_name="Second Project",
            description="Second",
            created_date=date(2024, 1, 1),
            lifecycle_status="ACTIVE",
        )
        self.make_issue(project=other_proj, severity="Medium", created_date=date.today())

        self.login(self.admin)
        res = self.client.get(
            reverse("dashboard-analytics"),
            {"project": "PRJ-001"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["total_issues"], 1)
        self.assertEqual(res.data["by_severity"]["High"], 1)
        self.assertEqual(res.data["by_severity"]["Medium"], 0)

    def test_dashboard_analytics_developer_403(self):
        """DEVELOPER cannot access dashboard analytics."""
        self.login(self.dev)
        res = self.client.get(reverse("dashboard-analytics"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_dashboard_analytics_tester_403(self):
        """TESTER cannot access dashboard analytics."""
        self.login(self.tester)
        res = self.client.get(reverse("dashboard-analytics"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_dashboard_analytics_unauthenticated_401(self):
        """Unauthenticated request returns 401 Unauthorized."""
        res = self.client.get(reverse("dashboard-analytics"), format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_dashboard_analytics_db_query_efficiency(self):
        """Dashboard analytics uses database aggregations and runs in <= 6 queries."""
        from django.test.utils import CaptureQueriesContext
        from django.db import connection

        self.make_issue(project=self.project, status=self.st_open, severity="High", created_date=date.today())
        self.login(self.admin)

        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(reverse("dashboard-analytics"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertLessEqual(len(ctx.captured_queries), 6)

