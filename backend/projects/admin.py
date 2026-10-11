"""Register the Project model in Django admin."""

from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("project_id", "project_name", "lifecycle_status", "project_manager", "created_date")
    list_filter = ("lifecycle_status",)
    search_fields = ("project_id", "project_name")
    ordering = ("project_id",)
