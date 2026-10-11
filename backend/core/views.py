"""
Health-check view.

GET /api/health/ — public, no auth required.
Runs a trivial DB query to verify the PostgreSQL connection, then returns
{"status": "ok", "database": "connected"}.
"""

from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Return a simple health status including a database connectivity check."""
    # Run a trivial query to confirm the database is reachable.
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")

    return Response({"status": "ok", "database": "connected"})
