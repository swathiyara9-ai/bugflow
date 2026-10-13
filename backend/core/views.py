"""
Views for the core app.

- GET /api/health/      — public, no auth required.
- GET /api/system/status/ — ADMIN only: where the database lives (never secrets).
"""

from django.conf import settings
from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .permissions import IsAdmin


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Return a simple health status including a database connectivity check."""
    # Run a trivial query to confirm the database is reachable.
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")

    return Response({"status": "ok", "database": "connected"})


@api_view(["GET"])
@permission_classes([IsAuthenticated, IsAdmin])
def system_status(request):
    """
    GET /api/system/status/ — ADMIN only (403 for everyone else).

    Read-only connection card for the Database page: everything comes from
    Django settings (which read it from .env). The password and any other
    secret are NEVER part of the answer (rules.md section 5).
    """
    db = settings.DATABASES["default"]
    return Response(
        {
            "database_type": "PostgreSQL",
            "database_name": db.get("NAME", ""),
            "database_user": db.get("USER", ""),
            "host": db.get("HOST", ""),
            "port": db.get("PORT", ""),
            "application_status": "running",
            # The port THIS request came in on (the dev server uses 8000).
            "application_port": request.get_port(),
        }
    )
