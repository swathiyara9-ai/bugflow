# Generated manually for BugFlow Milestone 2

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("sprints", "0002_load_sprints"),
        ("issues", "0003_alter_issue_environment_alter_issue_priority"),
    ]

    operations = [
        migrations.AlterField(
            model_name="issue",
            name="sprint_id",
            field=models.ForeignKey(
                blank=True,
                db_column="sprint_id",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="issues",
                to="sprints.sprint",
            ),
        ),
        migrations.RenameField(
            model_name="issue",
            old_name="sprint_id",
            new_name="sprint",
        ),
    ]

