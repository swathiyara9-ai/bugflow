"""
Tests for Phase 3.1 (issue CRUD) and Phase 3.2 (assignment + status).

These tests build their own small fixture (users, one project, workflow states)
so they don't depend on the dataset import. Each test method logs in as the
role it needs and hits the API through the test client.
"""

from datetime import date

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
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


class IssueAPITests(APITestCase):
    """Shared fixture + helpers for issue endpoints."""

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


    # ------------------------------------------------------------------
    # CREATE
    # ------------------------------------------------------------------

    def test_create_as_tester_ok(self):
        self.login(self.tester)
        res = self.client.post(reverse("issue-list-create"), self.valid_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["status"], "Open")            # starts Open
        self.assertEqual(res.data["created_by_name"], "Tester")  # created_by = me
        self.assertEqual(res.data["priority_label"], "High")     # P1 -> High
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
            {"title": "New title", "priority": "P0"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["title"], "New title")
        self.assertEqual(res.data["priority"], "P0")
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

    def _set_status(self, issue, state):
        Issue.objects.filter(issue_id=issue.issue_id).update(status=state)

    def _status(self, user, issue, new_status):
        self.login(user)
        return self.client.post(
            reverse("issue-status", args=[issue.issue_id]),
            {"status": new_status},
            format="json",
        )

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

    def test_tester_testing_to_in_progress_ok(self):
        issue = self.make_issue()
        self._set_status(issue, self.st_test)
        res = self._status(self.tester, issue, "In Progress")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["status"], "In Progress")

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

