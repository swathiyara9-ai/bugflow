"""
Views for the issues app (architecture.md section 6, prd.md section 5 matrix).

- GET  /api/issues/            list (scoped by role), paginated, select_related,
                               with Phase 4.1 search / filters / ordering
- POST /api/issues/            create (ADMIN, PM, TESTER)
- GET  /api/issues/{id}/       detail (DEVELOPER only their own; others 404)
- PATCH /api/issues/{id}/      edit (ADMIN/PM any; TESTER own only; not DEVELOPER)
- DELETE /api/issues/{id}/     delete (ADMIN, PM)
- POST /api/issues/{id}/assign/  assign (ADMIN, PM)
- POST /api/issues/{id}/status/  change status (per can_change_status)
- GET  /api/dashboard/summary/   role-specific dashboard data (any logged-in user)
- GET  /api/reports/issue-summary/         totals + 50 newest rows (ADMIN, PM)
- GET  /api/reports/issue-summary/export/  the same rows as a CSV file (ADMIN, PM)

The status rule lives in issues/services.py (one place). The queryset scoping
for DEVELOPER lives in get_queryset so every endpoint respects it. The
aggregated numbers for the dashboard/reports live in issues/analytics.py.
"""

import csv
import io
from datetime import date

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from core.permissions import IsAdminOrPM, IsTester, OrPermission

from .analytics import (
    MAX_REPORT_ROWS,
    counts_by_status,
    counts_by_type,
    dashboard_summary,
    report_queryset,
    report_rows,
)
from .filters import IssueFilterSet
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

    # --- Phase 4.1: server-side search, exact filters and ordering ---
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = IssueFilterSet  # project, issue_type, status, priority,
    #                                  severity, assigned_to, created_by ("me" ok)
    search_fields = ["title", "issue_id"]  # ?search= -> title OR issue_id, icontains
    ordering_fields = ["created_date", "updated_date", "priority", "issue_id"]
    ordering = ["-created_date", "issue_id"]  # default stays newest first

    def get_queryset(self):
        # Newest first, scoped by role (filters/search are applied ON TOP of
        # this scoped queryset, so a DEVELOPER can never see other people's
        # issues through a filter).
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


# ---------------------------------------------------------------------------
# Phase 4.1: dashboard, reports and CSV export
# ---------------------------------------------------------------------------

class IssueModulesView(APIView):
    """GET /api/issues/modules/ — sorted distinct module names (any logged-in user)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        project = request.query_params.get("project") or None
        qs = _scoped_queryset(request.user)
        if project:
            qs = qs.filter(project=project)
        modules = sorted(
            {m for m in qs.values_list("component", flat=True) if m and str(m).strip()}
        )
        return Response(modules)


class DashboardSummaryView(APIView):
    """GET /api/dashboard/summary/ — role-specific data (any logged-in user).

    The numbers and lists are built by issues/analytics.py with database
    aggregation, one query each (never a Python loop over all issues).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(dashboard_summary(request.user))


# The CSV columns are the same fields as the JSON "rows" of the report.
REPORT_CSV_COLUMNS = [
    "issue_id",
    "title",
    "issue_type",
    "priority",
    "status",
    "assigned_to_name",
    "created_date",
]


def _csv_safe(value):
    """Make one CSV cell safe to open in Excel (CSV injection protection).

    A cell starting with =, +, - or @ would be treated as a FORMULA by
    spreadsheet programs, so we prefix it with a single quote and it is
    shown as plain text instead (phase 4.1 requirement).
    """
    if value is None:
        return ""
    text = str(value)
    if text[:1] in ("=", "+", "-", "@"):
        return "'" + text
    return text


class IssueReportView(APIView):
    """GET /api/reports/issue-summary/ — totals + the 50 newest rows (ADMIN, PM).

    Optional ?project=<project_id>. A PM filtering by a project they do not
    manage gets an empty result (scoping lives in analytics.report_queryset).
    """

    permission_classes = [IsAuthenticated, IsAdminOrPM]

    def get(self, request):
        project = request.query_params.get("project") or None
        qs = report_queryset(request.user, project)
        return Response(
            {
                "total": qs.count(),
                "by_type": counts_by_type(qs),
                "by_status": counts_by_status(qs),
                "rows": report_rows(qs, limit=MAX_REPORT_ROWS),
            }
        )


class IssueReportExportView(APIView):
    """GET /api/reports/issue-summary/export/ — the same rows as a CSV download
    (same roles and filters as the report above, but ALL matching rows)."""

    permission_classes = [IsAuthenticated, IsAdminOrPM]

    def get(self, request):
        project = request.query_params.get("project") or None
        rows = report_rows(report_queryset(request.user, project))  # no limit

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(REPORT_CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_safe(row[column]) for column in REPORT_CSV_COLUMNS])

        # A plain Django response: text/csv + a download filename, so the
        # browser saves the file instead of showing JSON.
        response = HttpResponse(buffer.getvalue(), content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="bugflow-issue-summary.csv"'
        return response


