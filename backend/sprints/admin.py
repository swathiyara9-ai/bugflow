"""
Admin configuration for the sprints app.
"""

from django.contrib import admin
from .models import Sprint


@admin.register(Sprint)
class SprintAdmin(admin.ModelAdmin):
    list_display = [
        "sprint_id",
        "sprint_name",
        "project",
        "status",
        "start_date",
        "end_date",
        "created_by",
    ]
    list_filter = ["status", "project"]
    search_fields = ["sprint_id", "sprint_name", "goal"]

