"""
Management command: python manage.py import_dataset

Reads the CSV files from backend/data/ and loads them into PostgreSQL.

Import order (parents first): workflow_states → users → projects → sprints → issues.
Idempotent: uses update_or_create on the text primary key so running twice
does not create duplicates. Issues with duplicate_of links are handled in
a second pass after all issues exist.

See architecture.md §7 and rules.md §6 for the full specification.
"""

import csv
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from issues.models import Issue, WorkflowState
from projects.models import Project
from sprints.models import Sprint


DATA_DIR = Path(settings.BASE_DIR) / "data"

_PRIORITY_MAP = {"P0": "P1", "P1": "P2", "P2": "P3", "P3": "P4"}


def _blank_to_none(value):
    """Convert empty / whitespace-only strings to None."""
    if value is None or str(value).strip() == "":
        return None
    return str(value).strip()


def _to_bool(value):
    """Convert a CSV string like 'True'/'False' to a Python bool."""
    return str(value).strip().lower() in ("true", "1", "yes")


def _to_date(value):
    """Parse 'YYYY-MM-DD' into a date, or None if blank."""
    value = _blank_to_none(value)
    if value is None:
        return None
    return date.fromisoformat(value)


def _to_int(value):
    """Parse an integer, or None if blank."""
    value = _blank_to_none(value)
    if value is None:
        return None
    return int(value)


def _to_float(value):
    """Parse a float, or None if blank."""
    value = _blank_to_none(value)
    if value is None:
        return None
    return float(value)


class Command(BaseCommand):
    help = "Import CSV dataset from backend/data/ into PostgreSQL."

    # ------------------------------------------------------------------
    # Import helpers – one per table
    # ------------------------------------------------------------------

    def _import_workflow_states(self):
        """Import workflow_states.csv → WorkflowState."""
        path = DATA_DIR / "workflow_states.csv"
        count = 0
        with open(path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                WorkflowState.objects.update_or_create(
                    state_id=row["state_id"].strip(),
                    defaults={
                        "state_name": row["state_name"].strip(),
                        "sequence": int(row["sequence"]),
                        "terminal": _to_bool(row["terminal"]),
                    },
                )
                count += 1
        self.stdout.write(f"  WorkflowState: {count} rows")
        return count

    def _import_users(self):
        """Import users.csv → User (set password from DEMO_PASSWORD)."""
        path = DATA_DIR / "users.csv"
        demo_password = settings.DEMO_PASSWORD
        count = 0
        with open(path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                user, _created = User.objects.update_or_create(
                    user_id=row["user_id"].strip(),
                    defaults={
                        "display_name": row["display_name"].strip(),
                        "email": row["email"].strip(),
                        "role": row["role"].strip(),
                        "is_active": _to_bool(row["active"]),
                    },
                )
                # Always (re-)set the demo password so it stays consistent.
                user.set_password(demo_password)
                user.save(update_fields=["password"])
                count += 1
        self.stdout.write(f"  User: {count} rows")
        return count

    def _import_projects(self):
        """Import projects.csv → Project."""
        path = DATA_DIR / "projects.csv"
        count = 0
        with open(path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                pm_id = _blank_to_none(row["project_manager_id"])
                Project.objects.update_or_create(
                    project_id=row["project_id"].strip(),
                    defaults={
                        "project_name": row["project_name"].strip(),
                        "description": row["description"].strip(),
                        "created_date": _to_date(row["created_date"]),
                        "project_manager_id": pm_id,
                        "lifecycle_status": row["lifecycle_status"].strip(),
                    },
                )
                count += 1
        self.stdout.write(f"  Project: {count} rows")
        return count

    def _import_sprints(self):
        """Import sprints.csv → Sprint."""
        path = DATA_DIR / "sprints.csv"
        count = 0
        with open(path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                Sprint.objects.update_or_create(
                    sprint_id=row["sprint_id"].strip(),
                    defaults={
                        "project_id": row["project_id"].strip(),
                        "sprint_name": row["sprint_name"].strip(),
                        "start_date": _to_date(row["start_date"]),
                        "end_date": _to_date(row["end_date"]),
                        "status": row["status"].strip().upper(),
                    },
                )
                count += 1
        self.stdout.write(f"  Sprint: {count} rows")
        return count

    def _import_issues(self):
        """
        Import issues.csv → Issue.

        Two passes:
        1. Create/update every issue with duplicate_of = None.
        2. Set duplicate_of links for rows that reference another issue.
        """
        path = DATA_DIR / "issues.csv"
        rows = []
        with open(path, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        # --- Pass 1: create or update all issues (no duplicate_of yet) ---
        for row in rows:
            assigned_to_id = _blank_to_none(row["assigned_to"])
            status_name = row["status"].strip()

            Issue.objects.update_or_create(
                issue_id=row["issue_id"].strip(),
                defaults={
                    "title": row["title"].strip(),
                    "description": row["description"].strip(),
                    "issue_type": row["issue_type"].strip(),
                    "severity": row["severity"].strip(),
                    "priority": _PRIORITY_MAP.get(row["priority"].strip(), row["priority"].strip()),
                    # FK by to_field="state_name" – pass the state_name value
                    # via the _id column which Django maps to the to_field.
                    "status_id": status_name,
                    "project_id": row["project_id"].strip(),
                    "assigned_to_id": assigned_to_id,
                    "created_by_id": row["created_by"].strip(),
                    "created_date": _to_date(row["created_date"]),
                    "updated_date": _to_date(row["updated_date"]),
                    "resolved_date": _to_date(row.get("resolved_date", "")),
                    "component": _blank_to_none(row.get("component", "")),
                    "environment": _blank_to_none(row.get("environment", "")),
                    "steps_to_reproduce": _blank_to_none(row.get("steps_to_reproduce", "")),
                    "expected_result": _blank_to_none(row.get("expected_result", "")),
                    "actual_result": _blank_to_none(row.get("actual_result", "")),
                    "business_impact": _blank_to_none(row.get("business_impact", "")),
                    "resolution_summary": _blank_to_none(row.get("resolution_summary", "")),
                    "root_cause": _blank_to_none(row.get("root_cause", "")),
                    "resolution_time_hours": _to_float(row.get("resolution_time_hours", "")),
                    "reopen_count": _to_int(row.get("reopen_count", "")),
                    "is_duplicate": _to_bool(row.get("is_duplicate", "False")),
                    "sprint_id": _blank_to_none(row.get("sprint_id", "")),
                },
            )

        # --- Pass 2: set duplicate_of links ---
        dup_count = 0
        for row in rows:
            dup_id = _blank_to_none(row.get("duplicate_of_issue_id", ""))
            if dup_id:
                Issue.objects.filter(issue_id=row["issue_id"].strip()).update(
                    duplicate_of_id=dup_id
                )
                dup_count += 1

        count = len(rows)
        self.stdout.write(f"  Issue: {count} rows ({dup_count} with duplicate_of)")
        return count

    # ------------------------------------------------------------------
    # Main handle
    # ------------------------------------------------------------------

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING("Importing dataset…"))

        ws_count = self._import_workflow_states()
        user_count = self._import_users()
        proj_count = self._import_projects()
        sprint_count = self._import_sprints()
        issue_count = self._import_issues()

        # --- Summary ---
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=== Row counts ==="))
        self.stdout.write(f"  WorkflowState : {ws_count}")
        self.stdout.write(f"  User          : {user_count}")
        self.stdout.write(f"  Project       : {proj_count}")
        self.stdout.write(f"  Sprint        : {sprint_count}")
        self.stdout.write(f"  Issue         : {issue_count}")

        # Status breakdown
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=== Issues per status ==="))
        for ws in WorkflowState.objects.order_by("sequence"):
            n = Issue.objects.filter(status=ws).count()
            self.stdout.write(f"  {ws.state_name:<15} {n}")

        # Sample login per role (never print the password – rules.md §5)
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=== Sample login per role ==="))
        for role_value, role_label in User.Role.choices:
            sample = User.objects.filter(role=role_value).first()
            if sample:
                self.stdout.write(f"  {role_label:<20} {sample.email}")

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Import complete."))
