"""URL routes for the issues app (mounted under /api/)."""

from django.urls import path

from . import views

urlpatterns = [
    # Workflow states (status dropdown source)
    path("workflow-states/", views.WorkflowStateListView.as_view(), name="workflow-states"),
    # Distinct module names for autocomplete (any logged-in user)
    path(
        "issues/modules/",
        views.IssueModulesView.as_view(),
        name="issue-modules",
    ),
    path("issues/", views.IssueListCreateView.as_view(), name="issue-list-create"),
    # Issue detail: retrieve / patch / delete
    path("issues/<str:issue_id>/", views.IssueDetailView.as_view(), name="issue-detail"),
    # Assign a developer (ADMIN/PM)
    path(
        "issues/<str:issue_id>/assign/",
        views.IssueAssignView.as_view(),
        name="issue-assign",
    ),
    # Change status (per can_change_status)
    path(
        "issues/<str:issue_id>/status/",
        views.IssueStatusView.as_view(),
        name="issue-status",
    ),
    # Get allowed transitions for current user
    path(
        "issues/<str:issue_id>/transitions/",
        views.IssueTransitionsView.as_view(),
        name="issue-transitions",
    ),
    # Dashboard summary (role-specific, any logged-in user)
    path(
        "dashboard/summary/",
        views.DashboardSummaryView.as_view(),
        name="dashboard-summary",
    ),
    # Dashboard analytics (ADMIN, PM) - Phase M3.4
    path(
        "dashboard/analytics/",
        views.DashboardAnalyticsView.as_view(),
        name="dashboard-analytics",
    ),
    # Reports (ADMIN, PM)
    path(
        "reports/issue-summary/",
        views.IssueReportView.as_view(),
        name="report-issue-summary",
    ),
    path(
        "reports/issue-summary/export/",
        views.IssueReportExportView.as_view(),
        name="report-issue-summary-export",
    ),
    # Analytics (ADMIN, PM) - Phase M3.3
    path(
        "analytics/defect-density/",
        views.AnalyticsDefectDensityView.as_view(),
        name="analytics-defect-density",
    ),
    path(
        "analytics/resolution-time/",
        views.AnalyticsResolutionTimeView.as_view(),
        name="analytics-resolution-time",
    ),
    path(
        "analytics/status-breakdown/",
        views.AnalyticsStatusBreakdownView.as_view(),
        name="analytics-status-breakdown",
    ),
    path(
        "analytics/trends/",
        views.AnalyticsTrendsView.as_view(),
        name="analytics-trends",
    ),
    path(
        "analytics/fix-rate/",
        views.AnalyticsFixRateView.as_view(),
        name="analytics-fix-rate",
    ),
]
