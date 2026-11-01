"""
Backfill tests: run the backfill function twice on a temporary database with
several issues; exactly one CREATED row per issue, actor is the creator,
message ends with "(backfilled)".
"""
import importlib

from django.apps import apps
from django.utils import timezone

from issues.models import Issue

from .helpers import CollabFixture

_backfill = importlib.import_module(
    "collaboration.migrations.0002_backfill_created_activity"
)
forwards = _backfill.forwards

from ..models import Activity  # noqa: E402


class BackfillTests(CollabFixture):

    def test_backfill_runs_twice_one_row_per_issue(self):
        # Create several issues directly (no CREATED activity exists yet).
        issues = []
        for i, user in enumerate([self.tester, self.dev_assigned, self.pm]):
            issues.append(Issue.objects.create(
                issue_id=f"BUG-9001{i}",
                title=f"Issue {i}",
                description="d",
                issue_type="Bug",
                severity="Low",
                priority="P3",
                status=self.st_open,
                project=self.project,
                created_by=user,
                created_date=timezone.now().date(),
                updated_date=timezone.now().date(),
            ))

        # Run the backfill twice; it must be idempotent.
        forwards(apps, None)
        forwards(apps, None)

        for issue in issues:
            rows = Activity.objects.filter(issue=issue, action="CREATED")
            self.assertEqual(
                rows.count(), 1,
                f"expected exactly one CREATED row for {issue.issue_id}",
            )
            row = rows.first()
            self.assertEqual(row.actor, issue.created_by)
            self.assertTrue(
                row.message.endswith("(backfilled)"),
                f"message should end with '(backfilled)': {row.message}",
            )
