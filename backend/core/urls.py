"""
Core app URL patterns.

This module is the single entry-point for all /api/ routes.
App-specific URLs will be included here as they are built in later phases.
"""

from django.urls import include, path

from . import views

urlpatterns = [
    # Public health check
    path("health/", views.health_check, name="health-check"),
    # Database / system status (ADMIN only)
    path("system/status/", views.system_status, name="system-status"),
    # Auth + user management (accounts app)
    path("", include("accounts.urls")),
    # Sprints + backlog (sprints app)
    path("", include("sprints.urls")),
    # Issues + workflow states (issues app)
    path("", include("issues.urls")),
    # Projects (projects app)
    path("", include("projects.urls")),
    # Collaboration (comments, attachments, activity)
    path("", include("collaboration.urls")),
    # GitHub Integration (Phase M3.5)
    path("", include("githublink.urls")),
]
