"""
Shared DRF permission classes for BugFlow.

A permission class is a gate that runs *before* a view. It answers one question:
"is this logged-in user's role allowed to do this?"

Role names come from prd.md section 5: ADMIN / PROJECT_MANAGER / DEVELOPER / TESTER.

Each class also requires the user to be logged in. DRF turns "not logged in"
into 401 and "wrong role" into 403 automatically, which is exactly what
prd.md section 5 asks for.
"""

from rest_framework.permissions import BasePermission


def _role(user):
    """Return the user's role string, or None if not logged in."""
    if user and user.is_authenticated:
        return getattr(user, "role", None)
    return None


class OrPermission(BasePermission):
    """
    Combine several permission classes with OR (pass if ANY passes).
    DRF permission instances don't support the '|' operator, so we use this
    small wrapper: OrPermission(IsAdminOrPM(), IsTester()).
    """

    def __init__(self, *perms):
        self.perms = perms

    def has_permission(self, request, view):
        return any(p.has_permission(request, view) for p in self.perms)


class IsAdmin(BasePermission):
    """Allow only ADMIN users."""

    def has_permission(self, request, view):
        return _role(request.user) == "ADMIN"


class IsAdminOrPM(BasePermission):
    """Allow ADMIN and PROJECT_MANAGER users."""

    def has_permission(self, request, view):
        return _role(request.user) in ("ADMIN", "PROJECT_MANAGER")


class IsDeveloper(BasePermission):
    """Allow only DEVELOPER users."""

    def has_permission(self, request, view):
        return _role(request.user) == "DEVELOPER"


class IsTester(BasePermission):
    """Allow only TESTER users."""

    def has_permission(self, request, view):
        return _role(request.user) == "TESTER"
