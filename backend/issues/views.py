"""
Views for the issues app (architecture.md section 6, prd.md section 5 matrix).

- GET  /api/issues/            list (scoped by role), paginated, select_related
- POST /api/issues/            create (ADMIN, PM, TESTER)
- GET  /api/issues/{id}/       detail (DEVELOPER only their own; others 404)
- PATCH /api/issues/{id}/      edit (ADMIN/PM any; TESTER own only; not DEVELOPER)
- DELETE /api/issues/{id}/     delete (ADMIN, PM)
- POST /api/issues/{id}/assign/  assign (ADMIN, PM)
- POST /api/issues/{id}/status/  change status (per can_change_status)

The status rule lives in issues/services.py (one place). The queryset scoping
for DEVELOPER lives in get_queryset so every endpoint respects it.
"""

from datetime import date

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from core.permissions import IsAdminOrPM, IsTester, OrPermission

from .models import Issue, WorkflowState
from .serializers import IssueSerializer, WorkflowStateSerializer
from .services import can_change_status, create_issue_with_next_id


def _scoped_queryset(user):
    """
    Every issue queryset, scoped by role.
    DEVELOPER sees only issues assigned to them (rules.md section 7).
    Others see all. select_related avoids N+1 queries on the list.
    """
    qs = Issue.objects.select_related(
        "status", "project", "assigned_to", "created_by"
    )
    if user.role == "DEVELOPER":
        qs = qs.filter(assigned_to=user)
    return qs


class WorkflowStateListView(generics.ListAPIView):
    """GET /api/workflow-states/ — the status list (any logged-in user)."""

    serializer_class = WorkflowStateSerializer
    queryset = WorkflowState.objects.all().order_by("sequence")
    permission_classes = [IsAuthenticated]


class IssueListCreateView(generics.ListCreateAPIView):
    serializer_class = IssueSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Newest first, scoped by role.
        return _scoped_queryset(self.request.user).order_by("-created_date", "issue_id")

    def get_permissions(self):
        # Create is ADMIN/PM/TESTER (not DEVELOPER). Listing just needs login.
        if self.request.method == "POST":
            return [IsAuthenticated(), OrPermission(IsAdminOrPM(), IsTester())]
        return [IsAuthenticated()]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        open_state = WorkflowState.objects.get(state_name="Open")
        # Build the issue via the service so the id is generated safely.
        # status is fixed to Open; created_by is the logged-in user.
        fields = dict(serializer.validated_data)
        fields.pop("status", None)  # ignore any client-sent status
        issue = create_issue_with_next_id(
            status=open_state,
            created_by=request.user,
            created_date=date.today(),
            updated_date=date.today(),
            **fields,
        )
        return Response(self.get_serializer(issue).data, status=status.HTTP_201_CREATED)


class IssueDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    detail  -> scoped queryset (DEVELOPER only their own; else 404)
    PATCH  edit    -> ADMIN/PM any; TESTER only own; DEVELOPER 403
    DELETE delete  -> ADMIN/PM only
    """

    serializer_class = IssueSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "issue_id"

    def get_queryset(self):
        # Scoped by role, so a DEVELOPER asking for someone else's issue -> 404.
        return _scoped_queryset(self.request.user)

    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsAuthenticated(), IsAdminOrPM()]
        # PATCH permission is decided per-object below (admin/pm vs tester-own).
        return [IsAuthenticated()]

    def patch(self, request, *args, **kwargs):
        user = request.user
        # DEVELOPER can never edit issue details.
        if user.role == "DEVELOPER":
            return Response(
                {"detail": "Developers cannot edit issues."},
                status=status.HTTP_403_FORBIDDEN,
            )
        instance = self.get_object()
        # A TESTER may only edit issues they created.
        if user.role == "TESTER" and instance.created_by_id != user.user_id:
            return Response(
                {"detail": "You can only edit issues you created."},
                status=status.HTTP_403_FORBIDDEN,
            )
        # Read-only fields (issue_id, status, assigned_to, created_by, dates) are
        # excluded by the serializer, so a client can't change them via PATCH.
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        # Explicitly stamp updated_date on every successful edit.
        serializer.save(updated_date=date.today())
        return Response(serializer.data, status=status.HTTP_200_OK)


class IssueAssignView(APIView):
    """POST /api/issues/{issue_id}/assign/  {assigned_to: <user_id> or null}."""

    permission_classes = [IsAuthenticated, IsAdminOrPM]

    def post(self, request, issue_id):
        issue = get_object_or_404(Issue, issue_id=issue_id)

        # Closed issues are final (prd.md section 6): they cannot be
        # reassigned or unassigned. The frontend also hides the Assign button.
        if issue.status.state_name == "Closed":
            return Response(
                {"detail": "Closed issues cannot be reassigned"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # assigned_to may be a user_id or null (to unassign).
        if "assigned_to" not in request.data:
            return Response(
                {"detail": "Send 'assigned_to' (a user id, or null to unassign)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        target_id = request.data.get("assigned_to")

        if target_id in (None, ""):
            issue.assigned_to = None
        else:
            target = User.objects.filter(user_id=target_id).first()
            if target is None:
                return Response(
                    {"detail": "That user does not exist."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if target.role != "DEVELOPER":
                return Response(
                    {"detail": "Issues can only be assigned to a developer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if not target.is_active:
                return Response(
                    {"detail": "That developer is not active."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            issue.assigned_to = target

        issue.updated_date = date.today()
        issue.save()
        return Response(IssueSerializer(issue).data, status=status.HTTP_200_OK)


class IssueStatusView(APIView):
    """POST /api/issues/{issue_id}/status/  {status: <state name>}."""

    permission_classes = [IsAuthenticated]

    def post(self, request, issue_id):
        # Scoped queryset -> a DEVELOPER changing someone else's issue gets 404.
        issue = get_object_or_404(_scoped_queryset(request.user), issue_id=issue_id)

        new_status = request.data.get("status")
        if not new_status:
            return Response(
                {"detail": "Send 'status' (a status name)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # The single rule function decides allowed / 400 / 403 (see services.py).
        allowed, http_status, message = can_change_status(request.user, issue, new_status)
        if not allowed:
            return Response({"detail": message}, status=http_status)

        issue.status = WorkflowState.objects.get(state_name=new_status)
        # Set resolved_date the moment the issue becomes Resolved.
        if new_status == "Resolved" and not issue.resolved_date:
            issue.resolved_date = date.today()
        issue.updated_date = date.today()
        issue.save()
        return Response(IssueSerializer(issue).data, status=status.HTTP_200_OK)

