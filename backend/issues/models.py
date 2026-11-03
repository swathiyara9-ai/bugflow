"""
Issue-tracking models – WorkflowState (status lookup) and Issue.

Fields, choices, FKs, indexes and on_delete rules match architecture.md §4.
"""

from datetime import date

from django.conf import settings
from django.db import models

from projects.models import Project


class WorkflowState(models.Model):
    """Lookup table for issue statuses (Open, In Progress, Testing, Resolved, Closed)."""

    state_id = models.CharField(max_length=10, primary_key=True)
    state_name = models.CharField(max_length=30, unique=True)
    sequence = models.IntegerField()  # 1–5, defines the lifecycle order
    terminal = models.BooleanField(default=False)  # True for Resolved, Closed

    class Meta:
        ordering = ["sequence"]

    def __str__(self):
        return self.state_name


class Issue(models.Model):
    """A bug, feature request or other work item filed against a project."""

    # --- choice sets ---
    class IssueType(models.TextChoices):
        BUG = "Bug", "Bug"
        FEATURE_REQUEST = "Feature Request", "Feature Request"
        ENHANCEMENT = "Enhancement", "Enhancement"
        SUPPORT_TICKET = "Support Ticket", "Support Ticket"
        TECHNICAL_DEBT = "Technical Debt", "Technical Debt"

    class Severity(models.TextChoices):
        CRITICAL = "Critical", "Critical"
        HIGH = "High", "High"
        MEDIUM = "Medium", "Medium"
        LOW = "Low", "Low"

    class Priority(models.TextChoices):
        P1 = "P1", "P1"
        P2 = "P2", "P2"
        P3 = "P3", "P3"
        P4 = "P4", "P4"

    class Environment(models.TextChoices):
        DEVELOPMENT = "Development", "Development"
        QA = "QA", "QA"
        STAGING = "Staging", "Staging"
        PRODUCTION = "Production", "Production"

    class BusinessImpact(models.TextChoices):
        CRITICAL = "Critical", "Critical"
        HIGH = "High", "High"
        MEDIUM = "Medium", "Medium"
        LOW = "Low", "Low"

    # --- primary key ---
    issue_id = models.CharField(max_length=20, primary_key=True)  # e.g. BUG-00001

    # --- required fields ---
    title = models.CharField(max_length=300)
    description = models.TextField()
    issue_type = models.CharField(max_length=30, choices=IssueType.choices)
    severity = models.CharField(max_length=20, choices=Severity.choices)
    priority = models.CharField(max_length=5, choices=Priority.choices)

    # --- foreign keys ---
    # Status points to WorkflowState by state_name so we can store "Open" etc.
    status = models.ForeignKey(
        WorkflowState,
        on_delete=models.PROTECT,
        to_field="state_name",
        related_name="issues",
        db_column="status",
    )
    # Project this issue belongs to – PROTECT so a project can't vanish
    project = models.ForeignKey(
        Project,
        on_delete=models.PROTECT,
        related_name="issues",
    )
    # Developer currently working on this issue – nullable (unassigned)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_issues",
    )
    # User who created this issue – PROTECT so the creator record stays
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_issues",
    )

    # --- dates ---
    # Not using auto_now_add / auto_now because the import command needs to
    # set explicit dates from the CSV.  default=date.today auto-fills for new
    # issues created through the API.
    created_date = models.DateField(default=date.today)
    updated_date = models.DateField(default=date.today)
    resolved_date = models.DateField(null=True, blank=True)

    # --- optional detail fields ---
    component = models.CharField(max_length=100, null=True, blank=True)
    environment = models.CharField(
        max_length=100,
        choices=Environment.choices,
        null=True,
        blank=True,
    )
    steps_to_reproduce = models.TextField(null=True, blank=True)
    expected_result = models.TextField(null=True, blank=True)
    actual_result = models.TextField(null=True, blank=True)
    business_impact = models.CharField(
        max_length=20,
        choices=BusinessImpact.choices,
        null=True,
        blank=True,
    )
    resolution_summary = models.TextField(null=True, blank=True)
    root_cause = models.CharField(max_length=300, null=True, blank=True)
    resolution_time_hours = models.FloatField(null=True, blank=True)
    reopen_count = models.IntegerField(null=True, blank=True)

    # --- duplicate tracking ---
    is_duplicate = models.BooleanField(default=False)
    duplicate_of = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="duplicates",
    )

    # --- sprint (foreign key to Sprint, using existing sprint_id database column) ---
    sprint = models.ForeignKey(
        "sprints.Sprint",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="issues",
        db_column="sprint_id",
    )

    class Meta:
        ordering = ["-created_date", "issue_id"]
        indexes = [
            models.Index(fields=["status"], name="idx_issue_status"),
            models.Index(fields=["priority"], name="idx_issue_priority"),
            models.Index(fields=["project"], name="idx_issue_project"),
            models.Index(fields=["assigned_to"], name="idx_issue_assigned_to"),
        ]

    def __str__(self):
        return f"{self.issue_id} – {self.title}"
