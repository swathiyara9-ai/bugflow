"""URL routes for the projects app (mounted under /api/)."""

from django.urls import path

from . import views

urlpatterns = [
    path("projects/", views.ProjectListCreateView.as_view(), name="project-list-create"),
    path("projects/<str:project_id>/", views.ProjectDetailView.as_view(), name="project-detail"),
]
