"""Register WorkflowState and Issue models in Django admin."""

from django.contrib import admin

from .models import Issue, WorkflowState


@admin.register(WorkflowState)
class WorkflowStateAdmin(admin.ModelAdmin):
    list_display = ("state_id", "state_name", "sequence", "terminal")
    ordering = ("sequence",)


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ("issue_id", "title", "issue_type", "status", "priority", "severity", "project", "assigned_to")
    list_filter = ("status", "priority", "severity", "issue_type", "project")
    search_fields = ("issue_id", "title")
    ordering = ("-created_date", "issue_id")
