"""
URL configuration for the sprints app (architecture.md §5).
"""

from django.urls import path
from . import views

urlpatterns = [
    path("sprints/", views.SprintListCreateView.as_view(), name="sprint-list"),
    path("sprints/<str:sprint_id>/", views.SprintDetailView.as_view(), name="sprint-detail"),
    path("sprints/<str:sprint_id>/start/", views.SprintStartView.as_view(), name="sprint-start"),
    path("sprints/<str:sprint_id>/complete/", views.SprintCompleteView.as_view(), name="sprint-complete"),
    path("sprints/<str:sprint_id>/board/", views.SprintBoardView.as_view(), name="sprint-board"),
    path("sprints/<str:sprint_id>/assign-issues/", views.SprintAssignIssuesView.as_view(), name="sprint-assign-issues"),
    path("sprints/<str:sprint_id>/remove-issues/", views.SprintRemoveIssuesView.as_view(), name="sprint-remove-issues"),
    path("backlog/", views.BacklogListView.as_view(), name="backlog-list"),
]

