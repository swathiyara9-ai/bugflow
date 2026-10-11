"""URL routes for the issues app (mounted under /api/)."""

from django.urls import path

from . import views

urlpatterns = [
    # Workflow states (status dropdown source)
    path("workflow-states/", views.WorkflowStateListView.as_view(), name="workflow-states"),
    # Issue list + create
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
]
