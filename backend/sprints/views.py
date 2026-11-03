"""
Views for the sprints app (architecture.md §5, prd.md §6).
"""

from django.core.exceptions import PermissionDenied, ValidationError as DjangoValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from issues.models import Issue
from issues.serializers import IssueSerializer
from projects.models import Project
from .models import Sprint
from .serializers import SprintBulkActionSerializer, SprintSerializer
from .services import (
    assign_issues_to_sprint,
    check_sprint_manage_permission,
    complete_sprint,
    get_sprint_board,
    get_sprint_summary,
    remove_issues_from_sprint,
    start_sprint,
)


class SprintListCreateView(APIView):
    """GET /api/sprints/ and POST /api/sprints/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Sprint.objects.select_related("project", "created_by").order_by("start_date", "sprint_id")
        project_id = request.query_params.get("project")
        sprint_status = request.query_params.get("status")

        if project_id:
            qs = qs.filter(project_id=project_id)
        if sprint_status:
            qs = qs.filter(status=sprint_status)

        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        if page is not None:
            serializer = SprintSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        serializer = SprintSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = SprintSerializer(data=request.data, context={"request": request})
        try:
            serializer.is_valid(raise_exception=True)
            sprint = serializer.save()
            return Response(SprintSerializer(sprint).data, status=status.HTTP_201_CREATED)
        except PermissionDenied as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except (ValidationError, DjangoValidationError) as exc:
            detail = exc.detail if hasattr(exc, "detail") else getattr(exc, "message_dict", str(exc))
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)


class SprintDetailView(APIView):
    """GET /api/sprints/{id}/, PATCH /api/sprints/{id}/, DELETE /api/sprints/{id}/"""

    permission_classes = [IsAuthenticated]

    def get(self, request, sprint_id):
        sprint = get_object_or_404(
            Sprint.objects.select_related("project", "created_by"), pk=sprint_id
        )
        data = SprintSerializer(sprint).data
        data["summary"] = get_sprint_summary(sprint, request.user)
        return Response(data)

    def patch(self, request, sprint_id):
        sprint = get_object_or_404(Sprint, pk=sprint_id)
        try:
            check_sprint_manage_permission(request.user, sprint)
            if sprint.status == Sprint.Status.COMPLETED:
                return Response(
                    {"detail": "Completed sprints cannot be edited."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer = SprintSerializer(
                sprint, data=request.data, partial=True, context={"request": request}
            )
            serializer.is_valid(raise_exception=True)
            updated = serializer.save()
            return Response(SprintSerializer(updated).data)
        except PermissionDenied as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except (ValidationError, DjangoValidationError) as exc:
            detail = exc.detail if hasattr(exc, "detail") else getattr(exc, "message_dict", str(exc))
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, sprint_id):
        sprint = get_object_or_404(Sprint, pk=sprint_id)
        try:
            check_sprint_manage_permission(request.user, sprint)
            if sprint.status != Sprint.Status.PLANNED:
                return Response(
                    {"detail": "Only planned sprints can be deleted."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if sprint.issues.exists():
                return Response(
                    {"detail": "Cannot delete a sprint that contains issues."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            sprint.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except PermissionDenied as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)


class SprintStartView(APIView):
    """POST /api/sprints/{id}/start/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, sprint_id):
        sprint = get_object_or_404(Sprint, pk=sprint_id)
        try:
            updated = start_sprint(request.user, sprint)
            return Response(SprintSerializer(updated).data)
        except PermissionDenied as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", getattr(exc, "messages", str(exc)))
            if isinstance(detail, dict) and "detail" in detail:
                detail = {"detail": detail["detail"]}
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)


class SprintCompleteView(APIView):
    """POST /api/sprints/{id}/complete/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, sprint_id):
        sprint = get_object_or_404(Sprint, pk=sprint_id)
        try:
            updated = complete_sprint(request.user, sprint)
            return Response(SprintSerializer(updated).data)
        except PermissionDenied as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", getattr(exc, "messages", str(exc)))
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)


class SprintBoardView(APIView):
    """GET /api/sprints/{id}/board/"""

    permission_classes = [IsAuthenticated]

    def get(self, request, sprint_id):
        sprint = get_object_or_404(
            Sprint.objects.select_related("project", "created_by"), pk=sprint_id
        )
        board_data = get_sprint_board(sprint, request.user)
        return Response(
            {
                "sprint": SprintSerializer(sprint).data,
                "summary": board_data["summary"],
                "columns": board_data["columns"],
            }
        )


class SprintAssignIssuesView(APIView):
    """POST /api/sprints/{id}/assign-issues/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, sprint_id):
        sprint = get_object_or_404(Sprint, pk=sprint_id)
        serializer = SprintBulkActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        issue_ids = serializer.validated_data["issue_ids"]

        try:
            assigned = assign_issues_to_sprint(request.user, sprint, issue_ids)
            return Response(
                {"detail": f"Assigned {len(assigned)} issue(s) to sprint.", "issue_ids": issue_ids},
                status=status.HTTP_200_OK,
            )
        except PermissionDenied as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", getattr(exc, "messages", str(exc)))
            if isinstance(detail, list) and detail:
                detail = {"detail": detail[0]}
            elif isinstance(detail, str):
                detail = {"detail": detail}
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)


class SprintRemoveIssuesView(APIView):
    """POST /api/sprints/{id}/remove-issues/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, sprint_id):
        sprint = get_object_or_404(Sprint, pk=sprint_id)
        serializer = SprintBulkActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        issue_ids = serializer.validated_data["issue_ids"]

        try:
            removed = remove_issues_from_sprint(request.user, sprint, issue_ids)
            return Response(
                {"detail": f"Removed {len(removed)} issue(s) from sprint.", "issue_ids": issue_ids},
                status=status.HTTP_200_OK,
            )
        except PermissionDenied as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", getattr(exc, "messages", str(exc)))
            if isinstance(detail, list) and detail:
                detail = {"detail": detail[0]}
            elif isinstance(detail, str):
                detail = {"detail": detail}
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)


class BacklogListView(APIView):
    """
    GET /api/backlog/?project=<id>&search=<query>
    Backlog issues: no sprint and status Open/In Progress/Testing.
    ADMIN: all projects.
    PROJECT_MANAGER: managed projects only.
    Others: 403 Forbidden.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role not in ("ADMIN", "PROJECT_MANAGER"):
            return Response(
                {"detail": "You do not have permission to view the backlog."},
                status=status.HTTP_403_FORBIDDEN,
            )

        project_id = request.query_params.get("project")
        if user.role == "PROJECT_MANAGER":
            if project_id:
                project = get_object_or_404(Project, pk=project_id)
                if project.project_manager_id != user.user_id:
                    return Response(
                        {"detail": "You can only view the backlog for projects you manage."},
                        status=status.HTTP_403_FORBIDDEN,
                    )
            else:
                managed_project_ids = list(
                    Project.objects.filter(project_manager=user).values_list("project_id", flat=True)
                )

        qs = Issue.objects.filter(
            sprint__isnull=True,
            status_id__in=["Open", "In Progress", "Testing"],
        ).select_related("project", "status", "assigned_to", "created_by").order_by("created_date", "issue_id")

        if project_id:
            qs = qs.filter(project_id=project_id)
        elif user.role == "PROJECT_MANAGER":
            qs = qs.filter(project_id__in=managed_project_ids)

        search_query = request.query_params.get("search")
        if search_query:
            qs = qs.filter(
                Q(title__icontains=search_query) | Q(issue_id__icontains=search_query)
            )

        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        if page is not None:
            serializer = IssueSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        serializer = IssueSerializer(qs, many=True)
        return Response(serializer.data)

