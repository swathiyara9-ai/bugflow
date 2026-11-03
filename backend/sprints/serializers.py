"""
Serializers for the sprints app (architecture.md §5).
"""

from rest_framework import serializers
from projects.models import Project

from .models import Sprint
from .services import generate_sprint_id, check_sprint_manage_permission


class SprintSerializer(serializers.ModelSerializer):
    """Read/Write serializer for Sprint objects."""

    project_name = serializers.CharField(source="project.project_name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True)

    class Meta:
        model = Sprint
        fields = [
            "sprint_id",
            "project",
            "project_name",
            "sprint_name",
            "goal",
            "start_date",
            "end_date",
            "status",
            "created_by",
            "created_by_name",
            "created_at",
        ]
        read_only_fields = [
            "sprint_id",
            "status",
            "created_by",
            "created_at",
        ]

    def validate(self, attrs):
        start_date = attrs.get("start_date") or (self.instance.start_date if self.instance else None)
        end_date = attrs.get("end_date") or (self.instance.end_date if self.instance else None)
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": ["End date must be greater than or equal to start date."]}
            )

        project = attrs.get("project") or (self.instance.project if self.instance else None)
        sprint_name = attrs.get("sprint_name") or (self.instance.sprint_name if self.instance else None)

        if project and sprint_name:
            qs = Sprint.objects.filter(project=project, sprint_name=sprint_name)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"sprint_name": ["A sprint with this name already exists in this project."]}
                )

        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        user = request.user if request else None
        project = validated_data["project"]

        # Permission check
        if user:
            check_sprint_manage_permission(user, project)
            validated_data["created_by"] = user

        # Generate sprint_id
        validated_data["sprint_id"] = generate_sprint_id(project.project_id)
        validated_data["status"] = Sprint.Status.PLANNED
        return super().create(validated_data)


class SprintBulkActionSerializer(serializers.Serializer):
    """Serializer for bulk issue assignment or removal."""

    issue_ids = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=False,
    )

