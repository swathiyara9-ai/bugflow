# Generated manually for BugFlow Milestone 2

import csv
import datetime
from pathlib import Path

from django.conf import settings
from django.db import migrations


def load_sprints_forward(apps, schema_editor):
    Sprint = apps.get_model("sprints", "Sprint")
    Project = apps.get_model("projects", "Project")
    csv_path = Path(settings.BASE_DIR) / "data" / "sprints.csv"

    # Check if issues reference sprints
    try:
        Issue = apps.get_model("issues", "Issue")
        has_sprints = Issue.objects.filter(sprint_id__isnull=False).exclude(sprint_id="").exists()
    except Exception:
        has_sprints = False

    if not csv_path.exists():
        if has_sprints:
            raise RuntimeError(
                f"backend/data/sprints.csv is missing at {csv_path}, but issues reference sprints."
            )
        return

    # If no projects exist in the database yet (e.g. running migrate on a fresh database
    # before import_dataset), we cannot insert sprints due to the foreign key constraint
    # on project_id. If no issues reference sprints, import_dataset will load projects then sprints.
    if not Project.objects.exists():
        if not has_sprints:
            return
        raise RuntimeError(
            "Cannot load sprints because projects_project is empty while issues reference sprints."
        )

    with open(csv_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sprint_id = row["sprint_id"].strip()
            if Sprint.objects.filter(sprint_id=sprint_id).exists():
                continue

            project_id = row["project_id"].strip()
            # Only create if the referenced project exists
            if not Project.objects.filter(project_id=project_id).exists():
                continue

            sprint_name = row["sprint_name"].strip()
            start_date = datetime.date.fromisoformat(row["start_date"].strip())
            end_date = datetime.date.fromisoformat(row["end_date"].strip())
            sprint_status = row["status"].strip().upper()

            Sprint.objects.create(
                sprint_id=sprint_id,
                project_id=project_id,
                sprint_name=sprint_name,
                start_date=start_date,
                end_date=end_date,
                status=sprint_status,
            )


def load_sprints_backward(apps, schema_editor):
    Sprint = apps.get_model("sprints", "Sprint")
    csv_path = Path(settings.BASE_DIR) / "data" / "sprints.csv"
    if not csv_path.exists():
        return

    sprint_ids = []
    with open(csv_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sprint_ids.append(row["sprint_id"].strip())

    Sprint.objects.filter(sprint_id__in=sprint_ids).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("sprints", "0001_initial"),
        ("issues", "0003_alter_issue_environment_alter_issue_priority"),
    ]

    operations = [
        migrations.RunPython(load_sprints_forward, load_sprints_backward),
    ]
