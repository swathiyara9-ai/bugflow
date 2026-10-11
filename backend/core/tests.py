"""
Tests for the import_dataset management command.

Verifies: row counts, idempotency (running twice gives the same counts),
status breakdown, FK integrity, duplicate_of validity, and unassigned issues.
"""

from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from issues.models import Issue, WorkflowState
from projects.models import Project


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

    def test_issue_count(self):
        self.assertEqual(Issue.objects.count(), 750)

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
