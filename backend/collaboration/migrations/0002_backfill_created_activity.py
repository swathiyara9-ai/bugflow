import datetime

from django.db import migrations
from django.utils import timezone


def forwards(apps, schema_editor):
    Issue = apps.get_model("issues", "Issue")
    Activity = apps.get_model("collaboration", "Activity")
    for issue in Issue.objects.select_related("created_by").all():
        if Activity.objects.filter(issue=issue, action="CREATED").exists():
            continue
        actor = issue.created_by
        created_at = timezone.make_aware(
            datetime.datetime.combine(issue.created_date, datetime.time.min),
            datetime.timezone.utc,
        )
        Activity.objects.create(
            issue=issue,
            actor=actor,
            action="CREATED",
            message=f"Issue created by {actor.display_name} (backfilled)",
            created_at=created_at,
        )


def backwards(apps, schema_editor):
    Activity = apps.get_model("collaboration", "Activity")
    Activity.objects.filter(action="CREATED", message__endswith="(backfilled)").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("collaboration", "0001_initial"),
        ("issues", "0003_alter_issue_environment_alter_issue_priority"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

