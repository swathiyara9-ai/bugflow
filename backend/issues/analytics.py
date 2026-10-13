"""
Aggregated reporting for the dashboard and the reports API (Phase 4.1).

Every number is calculated by the DATABASE (Count / F / annotate / values),
never by looping over the issue table in Python, so the dashboard stays fast
even with 750+ rows (phase 4.1 requirement).

Two shared rules live here so they exist in exactly ONE place (rules.md 4):
- by_status always contains ALL FIVE statuses and by_type ALL FIVE issue
  types, with 0 when nothing matches, so the frontend charts never miss a
  slice.
- report_queryset() is the ONE place that decides which issues a role may see
  in reports (ADMIN: everything, PROJECT_MANAGER: only projects they manage).
"""

from django.db.models import Count, F, Q

from accounts.models import User
from projects.models import Project

from .models import Issue
from .serializers import PRIORITY_LABELS

# The five statuses in workflow order - always all present in by_status.
ALL_STATUSES = ["Open", "In Progress", "Testing", "Resolved", "Closed"]
# The five issue types in model order - always all present in by_type.
ALL_ISSUE_TYPES = [choice.value for choice in Issue.IssueType]

MAX_RECENT = 5        # dashboard lists: "the 5 newest"
MAX_REPORT_ROWS = 50  # reports detail table: "the 50 newest rows"


# ---------------------------------------------------------------------------
# Shared aggregation helpers (one GROUP BY query each)
# ---------------------------------------------------------------------------

def counts_by_status(qs):
    """
    Count the issues in `qs` per status -> dict with all five statuses.

    .order_by() with no arguments clears the model's default ordering first,
    otherwise PostgreSQL would also group by the ordering columns and every
    count would come out as 1.
    """
    found = {
        row["status__state_name"]: row["n"]
        for row in qs.order_by().values("status__state_name").annotate(n=Count("issue_id"))
    }
    return {name: found.get(name, 0) for name in ALL_STATUSES}


def counts_by_type(qs):
    """Same idea as counts_by_status, but per issue type (all five always present)."""
    found = {
        row["issue_type"]: row["n"]
        for row in qs.order_by().values("issue_type").annotate(n=Count("issue_id"))
    }
    return {name: found.get(name, 0) for name in ALL_ISSUE_TYPES}


def _newest(qs, fields, rename=None):
    """
    The MAX_RECENT newest issues as plain dicts (one query).

    `fields` are model fields or annotation names; `rename` maps an output key
    to a model path (e.g. {"status_name": "status__state_name"}) so a foreign
    key comes back as a readable name. The alias must not equal a model field
    name, which is why we use status_name and rename it afterwards.
    """
    rename = rename or {}
    query = qs.annotate(**{key: F(path) for key, path in rename.items()})
    query = query.order_by("-created_date", "-issue_id").values(*fields)
    return list(query[:MAX_RECENT])


def _add_priority_label(rows):
    """Add the human priority label (P1 -> High) to a handful of rows."""
    for row in rows:
        row["priority_label"] = PRIORITY_LABELS.get(row["priority"], row["priority"])
    return rows


def _status_name_to_plain(rows):
    """Rename the status_name annotation to the API key "status"."""
    for row in rows:
        row["status"] = row.pop("status_name")
    return rows



# ---------------------------------------------------------------------------
# One builder per role (architecture.md section 6, prd.md section 7)
# ---------------------------------------------------------------------------

def _admin_summary():
    """ADMIN sees everything: totals for users/projects/issues + recent lists."""
    issues = Issue.objects.all()
    recent_issues = _status_name_to_plain(
        _newest(
            issues,
            ["issue_id", "title", "issue_type", "priority", "status_name"],
            {"status_name": "status__state_name"},
        )
    )
    _add_priority_label(recent_issues)
    recent_users = list(
        User.objects.order_by("-user_id").values("display_name", "email", "role")[:MAX_RECENT]
    )
    return {
        "role": "ADMIN",
        "total_users": User.objects.count(),
        "total_projects": Project.objects.count(),
        "total_issues": issues.count(),
        "by_status": counts_by_status(issues),
        "recent_issues": recent_issues,
        "recent_users": recent_users,
    }


def _pm_summary(user):
    """PROJECT_MANAGER: only issues inside the projects they manage."""
    managed = Project.objects.filter(project_manager=user)
    # One query: per managed project, totals + Open / In Progress counts.
    overview = list(
        managed.annotate(
            total_issues=Count("issues"),
            open_count=Count("issues", filter=Q(issues__status__state_name="Open")),
            in_progress_count=Count(
                "issues", filter=Q(issues__status__state_name="In Progress")
            ),
        )
        .order_by("project_id")
        .values(
            "project_id", "project_name", "total_issues", "open_count", "in_progress_count"
        )
    )
    project_overview = [
        {
            "project_id": row["project_id"],
            "project_name": row["project_name"],
            "total_issues": row["total_issues"],
            "open": row["open_count"],
            "in_progress": row["in_progress_count"],
        }
        for row in overview
    ]

    issues = Issue.objects.filter(project__project_manager=user)
    return {
        "role": "PROJECT_MANAGER",
        "my_projects": managed.count(),
        "total_issues": issues.count(),
        "by_status": counts_by_status(issues),
        "project_overview": project_overview,
    }


def _developer_summary(user):
    """DEVELOPER: only issues assigned to them."""
    issues = Issue.objects.filter(assigned_to=user)
    mine = _status_name_to_plain(
        _newest(
            issues,
            ["issue_id", "title", "priority", "status_name"],
            {"status_name": "status__state_name"},
        )
    )
    _add_priority_label(mine)
    return {
        "role": "DEVELOPER",
        "assigned_issues": issues.count(),
        "by_status": counts_by_status(issues),
        "my_assigned_issues": mine,
    }


def _tester_summary(user):
    """TESTER: only issues they created (reported)."""
    issues = Issue.objects.filter(created_by=user)
    recent = _status_name_to_plain(
        _newest(
            issues,
            ["issue_id", "title", "severity", "status_name"],
            {"status_name": "status__state_name"},
        )
    )
    return {
        "role": "TESTER",
        "reported_issues": issues.count(),
        "by_status": counts_by_status(issues),
        "recent_reported_issues": recent,
    }


def dashboard_summary(user):
    """Pick the dashboard shape for the user's role (architecture.md section 6)."""
    if user.role == "ADMIN":
        return _admin_summary()
    if user.role == "PROJECT_MANAGER":
        return _pm_summary(user)
    if user.role == "DEVELOPER":
        return _developer_summary(user)
    if user.role == "TESTER":
        return _tester_summary(user)
    # Cannot happen through the API (role is a choices field); answer with an
    # empty but well-formed payload instead of crashing.
    return {"role": user.role, "by_status": counts_by_status(Issue.objects.none())}


# ---------------------------------------------------------------------------
# Reports (ADMIN and PROJECT_MANAGER only - the views add the 403 gate)
# ---------------------------------------------------------------------------

def report_queryset(user, project_id=None):
    """
    The issues a role may see in the reports - the ONE place for that rule.

    ADMIN sees everything. A PROJECT_MANAGER only issues of the projects they
    manage, so asking for somebody else's project returns an EMPTY result.
    Other roles get an empty queryset (the views block them with 403 first).
    """
    if user.role == "ADMIN":
        qs = Issue.objects.all()
    elif user.role == "PROJECT_MANAGER":
        qs = Issue.objects.filter(project__project_manager=user)
    else:
        qs = Issue.objects.none()
    if project_id:
        # Applied AFTER the role scope, so a PM + unmanaged project -> empty.
        qs = qs.filter(project=project_id)
    return qs


def report_rows(qs, limit=None):
    """Detail rows for the report / CSV export, newest first (plain dicts)."""
    query = qs.annotate(
        status_name=F("status__state_name"),
        assigned_to_name=F("assigned_to__display_name"),
    )
    query = query.order_by("-created_date", "-issue_id").values(
        "issue_id",
        "title",
        "issue_type",
        "priority",
        "created_date",
        "status_name",
        "assigned_to_name",
    )
    if limit is not None:
        query = query[:limit]
    return [
        {
            "issue_id": row["issue_id"],
            "title": row["title"],
            "issue_type": row["issue_type"],
            "priority": row["priority"],
            "status": row["status_name"],
            "assigned_to_name": row["assigned_to_name"],
            "created_date": row["created_date"].isoformat(),
        }
        for row in query
    ]
