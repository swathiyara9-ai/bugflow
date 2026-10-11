"""
Serializers for the projects app.

Read is open to any logged-in user; create/update is ADMIN or PM only
(enforced in the view). project_manager may be null.
"""

from rest_framework import serializers

from .models import Project


class ProjectSerializer(serializers.ModelSerializer):
    # Readable extra so the UI can show the PM's name without another call.
    project_manager_name = serializers.CharField(
        source="project_manager.display_name", read_only=True
    )

    class Meta:
        model = Project
        fields = [
            "project_id",
            "project_name",
            "description",
            "created_date",
            "project_manager",
            "project_manager_name",
            "lifecycle_status",
        ]
        # project_id is the dataset text key; not editable through the API.
        read_only_fields = ["project_id"]
