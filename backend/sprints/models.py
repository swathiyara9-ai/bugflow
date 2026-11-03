"""
Sprint model for BugFlow (architecture.md §3.2, prd.md §6).
"""

from datetime import date
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from projects.models import Project


class Sprint(models.Model):
    """A time-boxed iteration belonging to a single project."""

    class Status(models.TextChoices):
        PLANNED = "PLANNED", "PLANNED"
        ACTIVE = "ACTIVE", "ACTIVE"
        COMPLETED = "COMPLETED", "COMPLETED"

    sprint_id = models.CharField(max_length=20, primary_key=True)  # e.g. SP-03-02
    project = models.ForeignKey(
        Project,
        on_delete=models.PROTECT,
        related_name="sprints",
    )
    sprint_name = models.CharField(max_length=100)
    goal = models.TextField(blank=True, default="")
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PLANNED,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_sprints",
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["start_date", "sprint_id"]
        unique_together = [("project", "sprint_name")]

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError(
                {"end_date": "End date must be greater than or equal to start date."}
            )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.sprint_id} – {self.sprint_name} ({self.project_id})"

