"""
Server-side filters for GET /api/issues/ (Phase 4.1, Milestone 2).

django-filter handles the exact-match params; DRF's SearchFilter (declared on
the view) handles ?search= over title / issue_id. All filters combine with
AND because a FilterSet applies every matching filter in turn.
"""

import django_filters

from .models import Issue


class IssueFilterSet(django_filters.FilterSet):
    """Exact-match filters for the issue list (?search= lives on the view)."""

    project = django_filters.CharFilter()        # project id, e.g. PRJ-001
    issue_type = django_filters.CharFilter()     # e.g. Bug
    status = django_filters.CharFilter()         # state name, e.g. Open
    priority = django_filters.CharFilter()       # P1..P4
    severity = django_filters.CharFilter()       # Critical..Low
    module = django_filters.CharFilter(field_name="component", lookup_expr="icontains")
    assigned_to = django_filters.CharFilter(method="filter_user")
    created_by = django_filters.CharFilter(method="filter_user")
    sprint = django_filters.CharFilter(field_name="sprint_id")

    class Meta:
        model = Issue
        fields = [
            "project",
            "issue_type",
            "status",
            "priority",
            "severity",
            "module",
            "assigned_to",
            "created_by",
            "sprint",
        ]

    def filter_user(self, queryset, name, value):
        """assigned_to / created_by accept 'me' for the logged-in user."""
        if value == "me":
            # The view only runs for authenticated users (IsAuthenticated).
            value = self.request.user.user_id
        return queryset.filter(**{name: value})
