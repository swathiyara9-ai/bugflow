"""
Root URL configuration for BugFlow.

All API endpoints live under /api/.
Admin site is at /admin/.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("core.urls")),
]
