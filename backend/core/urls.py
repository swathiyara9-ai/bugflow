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
    # Auth + user management (accounts app)
    path("", include("accounts.urls")),
]
