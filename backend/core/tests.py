"""
Tests for the import_dataset management command.

Verifies: row counts, idempotency (running twice gives the same counts),
status breakdown, FK integrity, duplicate_of validity, unassigned issues,
and sprint integrity (Milestone 2 Chunk 2.5).
"""

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from issues.models import Issue, WorkflowState
from projects.models import Project
from sprints.models import Sprint


class ImportDatasetTests(TestCase):
    """Run import_dataset twice and check every invariant."""

    @classmethod
    def setUpClass(cls):
        """Import twice before any test runs (class-level for speed)."""
        super().setUpClass()
        # First import
        call_command("import_dataset", verbosity=0)
        # Second import – must be idempotent
        call_command("import_dataset", verbosity=0)

    # ------------------------------------------------------------------
    # Row counts (must be identical after two imports)
    # ------------------------------------------------------------------

    def test_user_count(self):
        self.assertEqual(User.objects.count(), 20)

    def test_project_count(self):
        self.assertEqual(Project.objects.count(), 8)

    def test_workflow_state_count(self):
        self.assertEqual(WorkflowState.objects.count(), 5)

    def test_sprint_count(self):
        """Milestone 2: exactly 48 sprints are loaded from sprints.csv."""
        self.assertEqual(Sprint.objects.count(), 48)

    def test_issue_count(self):
        self.assertEqual(Issue.objects.count(), 750)

    def test_issues_with_sprint_count(self):
        """Milestone 2: exactly 532 issues are linked to a sprint."""
        self.assertEqual(Issue.objects.filter(sprint__isnull=False).count(), 532)

    def test_all_issue_sprints_belong_to_project(self):
        """Every issue's sprint belongs to the same project as the issue."""
        issues_with_sprint = Issue.objects.filter(sprint__isnull=False).select_related("sprint")
        for issue in issues_with_sprint:
            self.assertEqual(
                issue.project_id,
                issue.sprint.project_id,
                f"Issue {issue.issue_id} in project {issue.project_id} has sprint {issue.sprint_id} belonging to project {issue.sprint.project_id}",
            )

    # ------------------------------------------------------------------
    # Status breakdown (from rules.md §6)
    # ------------------------------------------------------------------

    def test_status_open(self):
        self.assertEqual(Issue.objects.filter(status__state_name="Open").count(), 114)

    def test_status_in_progress(self):
        self.assertEqual(Issue.objects.filter(status__state_name="In Progress").count(), 135)

    def test_status_testing(self):
        self.assertEqual(Issue.objects.filter(status__state_name="Testing").count(), 66)

    def test_status_resolved(self):
        self.assertEqual(Issue.objects.filter(status__state_name="Resolved").count(), 134)

    def test_status_closed(self):
        self.assertEqual(Issue.objects.filter(status__state_name="Closed").count(), 301)

    # ------------------------------------------------------------------
    # FK integrity – every FK on every issue resolves
    # ------------------------------------------------------------------

    def test_all_issue_statuses_resolve(self):
        """Every issue's status FK points to an existing WorkflowState."""
        issues_with_status = Issue.objects.select_related("status").all()
        for issue in issues_with_status:
            self.assertIsNotNone(
                issue.status,
                f"{issue.issue_id} has a broken status FK",
            )

    def test_all_issue_projects_resolve(self):
        """Every issue's project FK points to an existing Project."""
        issues_with_project = Issue.objects.select_related("project").all()
        for issue in issues_with_project:
            self.assertIsNotNone(
                issue.project,
                f"{issue.issue_id} has a broken project FK",
            )

    def test_all_issue_created_by_resolve(self):
        """Every issue's created_by FK points to an existing User."""
        issues_with_creator = Issue.objects.select_related("created_by").all()
        for issue in issues_with_creator:
            self.assertIsNotNone(
                issue.created_by,
                f"{issue.issue_id} has a broken created_by FK",
            )

    def test_all_assigned_issues_resolve(self):
        """Every assigned issue's assigned_to FK points to an existing User."""
        assigned = Issue.objects.filter(assigned_to__isnull=False).select_related("assigned_to")
        for issue in assigned:
            self.assertIsNotNone(
                issue.assigned_to,
                f"{issue.issue_id} has a broken assigned_to FK",
            )

    # ------------------------------------------------------------------
    # duplicate_of links
    # ------------------------------------------------------------------

    def test_duplicate_of_links_valid(self):
        """Every issue with duplicate_of points to an existing issue."""
        dups = Issue.objects.filter(duplicate_of__isnull=False).select_related("duplicate_of")
        self.assertGreater(dups.count(), 0, "Expected at least one duplicate_of link")
        for issue in dups:
            self.assertIsNotNone(
                issue.duplicate_of,
                f"{issue.issue_id} has a broken duplicate_of FK",
            )

    # ------------------------------------------------------------------
    # Unassigned issues: 66, all Open
    # ------------------------------------------------------------------

    def test_unassigned_count(self):
        """Exactly 66 issues have no assigned_to."""
        self.assertEqual(Issue.objects.filter(assigned_to__isnull=True).count(), 66)

    def test_unassigned_all_open(self):
        """Every unassigned issue has status Open."""
        unassigned = Issue.objects.filter(assigned_to__isnull=True)
        for issue in unassigned:
            self.assertEqual(
                issue.status_id,   # status_id stores state_name (to_field)
                "Open",
                f"{issue.issue_id} is unassigned but status is '{issue.status_id}', expected 'Open'",
            )


class SystemStatusTests(APITestCase):
    """
    Phase 4.1 – GET /api/system/status/ (ADMIN only).

    The answer may show WHERE the database lives, but never a password or
    any other secret (rules.md section 5).
    """

    PW = "Sup3rSecret!Pass"

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            email="sys-admin@example.org", password=cls.PW,
            display_name="Sys Admin", role="ADMIN",
        )
        cls.pm = User.objects.create_user(
            email="sys-pm@example.org", password=cls.PW,
            display_name="Sys PM", role="PROJECT_MANAGER",
        )
        cls.dev = User.objects.create_user(
            email="sys-dev@example.org", password=cls.PW,
            display_name="Sys Dev", role="DEVELOPER",
        )
        cls.tester = User.objects.create_user(
            email="sys-tester@example.org", password=cls.PW,
            display_name="Sys Tester", role="TESTER",
        )

    def login(self, user):
        res = self.client.post(
            reverse("login"), {"email": user.email, "password": self.PW}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_admin_200_with_expected_fields(self):
        self.login(self.admin)
        res = self.client.get(reverse("system-status"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["database_type"], "PostgreSQL")
        self.assertEqual(res.data["application_status"], "running")
        for key in ("database_name", "database_user", "host", "port", "application_port"):
            self.assertIn(key, res.data)
        # The application port is the port THIS request came in on.
        self.assertEqual(
            str(res.data["application_port"]), str(res.wsgi_request.get_port())
        )

    def test_non_admin_roles_get_403(self):
        for user in (self.pm, self.dev, self.tester):
            with self.subTest(role=user.role):
                self.client.credentials()          # drop the previous token
                self.login(user)
                res = self.client.get(reverse("system-status"))
                self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_without_token_401(self):
        res = self.client.get(reverse("system-status"))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_response_never_contains_a_password(self):
        self.login(self.admin)
        res = self.client.get(reverse("system-status"))
        # "password" must not appear anywhere in the raw response body ...
        self.assertNotIn("password", res.content.decode().lower())
        # ... and no key may be named like a secret.
        for key in res.data:
            self.assertNotIn("password", key.lower())
            self.assertNotIn("secret", key.lower())


# ==========================================================================
# Phase 5.1 – test-coverage audit additions (no app code changed).
# Small, single-purpose API tests that close gaps found when mapping every
# case ID in docs/test-cases.md to the existing backend tests.
# ==========================================================================


class HealthCheckTests(APITestCase):
    """DB-01 / SYS-05 – GET /api/health/ is public and checks the database."""

    def test_health_without_token_200(self):
        res = self.client.get(reverse("health-check"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, {"status": "ok", "database": "connected"})
