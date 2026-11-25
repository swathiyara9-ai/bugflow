"""
Serializers for the projects app.

Read is open to any logged-in user; create/update is ADMIN or PM only
(enforced in the view). project_manager may be null.
github_repo is editable only by ADMIN and must follow "owner/repo" format.
"""

import re
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from .models import Project

GITHUB_REPO_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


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
            "github_repo",
        ]
        # project_id is the dataset text key; not editable through the API.
        read_only_fields = ["project_id"]

    def validate_github_repo(self, value):
        if value is None or str(value).strip() == "":
            return None
        val = str(value).strip()
        if not GITHUB_REPO_PATTERN.match(val):
            raise serializers.ValidationError(
                "github_repo must be in 'owner/repo' format (e.g. 'octocat/Hello-World')."
            )
        return val

    def validate(self, attrs):
        attrs = super().validate(attrs)
        # Only ADMIN is allowed to set or change github_repo
        if "github_repo" in self.initial_data:
            current_repo = getattr(self.instance, "github_repo", None) if self.instance else None
            new_repo = attrs.get("github_repo")
            if new_repo != current_repo:
                request = self.context.get("request")
                user = getattr(request, "user", None)
                if user and user.role != "ADMIN":
                    raise PermissionDenied("Only administrators can set github_repo.")
        return attrs
