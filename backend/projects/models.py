"""
Project model – stores each software project tracked in BugFlow.

Fields match architecture.md §4 (projects_project table).
"""

from django.conf import settings
from django.db import models


class Project(models.Model):
    """A software project that issues are filed against."""

    project_id = models.CharField(max_length=20, primary_key=True)
    project_name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    created_date = models.DateField()
    # The PM who owns this project; null if unassigned.
    project_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_projects",
    )
    lifecycle_status = models.CharField(max_length=50, default="ACTIVE")
    github_repo = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="GitHub repository in owner/repo format, e.g. 'octocat/Hello-World'",
    )

    class Meta:
        ordering = ["project_id"]

    def __str__(self):
        return f"{self.project_id} – {self.project_name}"
