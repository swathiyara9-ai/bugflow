"""
Views for the projects app (architecture.md section 6).

- GET  /api/projects/        list projects (any logged-in user)
- POST /api/projects/        create a project (ADMIN, PM)
- GET  /api/projects/{id}/   project detail (any logged-in user)
- PATCH /api/projects/{id}/  edit a project (ADMIN, PM)
"""

from django.db import IntegrityError, transaction
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from core.permissions import IsAdmin, IsAdminOrPM

from .models import Project
from .serializers import ProjectSerializer


def _next_project_id():
    """Next PRJ-xxx id (highest existing number + 1, 3 digits like PRJ-009)."""
    highest = 0
    for project_id in Project.objects.filter(
        project_id__startswith="PRJ-"
    ).values_list("project_id", flat=True):
        try:
            num = int(project_id.split("-")[1])
        except (IndexError, ValueError):
            continue
        if num > highest:
            highest = num
    return highest + 1


class ProjectListCreateView(generics.ListCreateAPIView):
    serializer_class = ProjectSerializer
    queryset = Project.objects.all().order_by("project_id")

    def get_permissions(self):
        # Read is open to any logged-in user; only ADMIN/PM may create.
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdminOrPM()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        # project_id is a text primary key with no default, so the server
        # generates the next PRJ-xxx. Retry on a rare id collision.
        last_error = None
        for _ in range(5):
            project_id = f"PRJ-{_next_project_id():03d}"
            try:
                with transaction.atomic():
                    return serializer.save(project_id=project_id)
            except IntegrityError as exc:
                last_error = exc
                continue
        raise last_error if last_error else RuntimeError("Could not generate a project id.")


class ProjectDetailView(generics.RetrieveUpdateAPIView):
    # Read for all; update for ADMIN/PM. (No DELETE for projects in this milestone.)
    serializer_class = ProjectSerializer
    queryset = Project.objects.all()
    lookup_field = "project_id"

    def get_permissions(self):
        if self.request.method in ("PATCH", "PUT"):
            return [IsAuthenticated(), IsAdminOrPM()]
        return [IsAuthenticated()]
        

    def update(self, request, *args, **kwargs):
        # PUT and PATCH both end up here. ADMIN may change any project;
        # a PM only a project they manage (rules: "PM actions are limited
        # to projects they manage; enforce on the server").
        project = self.get_object()
        if not IsAdmin().has_permission(request, self):
            manager_id = getattr(project, "project_manager_id", project.project_manager)
            if str(manager_id) != str(request.user.pk):
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("You can only modify projects you manage.")
        return super().update(request, *args, **kwargs)

