"""
Aggregated reporting for the dashboard, reports API (Phase 4.1), project
analytics & software quality monitoring (Phase M3.3), and admin dashboard
defect trend visualization (Phase M3.4).

Every number is calculated by the DATABASE (Count / Avg / F / annotate / values),
never by looping over the issue table in Python, so the dashboard and analytics
stay fast even with 750+ rows (phase 4.1 / M3.3 / M3.4 requirement).

Shared rules living here (rules.md section 4):
- by_status always contains ALL FIVE statuses, by_type ALL FIVE issue types,
  and by_severity ALL FOUR severities, with 0 when nothing matches, so the
  frontend charts never miss a slice.
- report_queryset() is the ONE place that decides which issues a role may see
  in reports/analytics (ADMIN: everything, PROJECT_MANAGER: only projects they manage).
- trends_analytics() guarantees ALL 12 months are present in chronological order
  (0 when nothing matches).
"""

from datetime import date

from django.db.models import Avg, Count, ExpressionWrapper, F, Q, fields
from django.db.models.functions import TruncMonth

from accounts.models import User
from projects.models import Project

from .models import Issue
from .serializers import PRIORITY_LABELS

# The five statuses in workflow order - always all present in by_status.
ALL_STATUSES = ["Open", "In Progress", "Testing", "Resolved", "Closed"]
# The five issue types in model order - always all present in by_type.
ALL_ISSUE_TYPES = [choice.value for choice in Issue.IssueType]
# The four severities in model order - always all present in by_severity.
ALL_SEVERITIES = ["Critical", "High", "Medium", "Low"]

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


def counts_by_severity(qs):
    """Count issues in `qs` per severity -> dict with all four severities (M3.4)."""
    found = {
        row["severity"]: row["n"]
        for row in qs.order_by().values("severity").annotate(n=Count("issue_id"))
    }
    return {name: found.get(name, 0) for name in ALL_SEVERITIES}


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
    The issues a role may see in reports / analytics - the ONE place for that rule.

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


# ---------------------------------------------------------------------------
# Milestone 3 Day 3: Project Analytics & Software Quality Monitoring
# ---------------------------------------------------------------------------

def defect_density_analytics(user, project_id=None):
    """
    Defect density per project and per module (M3.3).
    All metrics computed in the database (Count / annotate / values).

    Returns:
      {
        "by_project": [{"project_id", "project_name", "issue_count", "module_count", "density"}],
        "by_module": [{"project_id", "module", "issue_count"}],
        "total_issues": int,
        "total_modules": int,
      }
    """
    if user.role == "ADMIN":
        projects_qs = Project.objects.all()
    elif user.role == "PROJECT_MANAGER":
        projects_qs = Project.objects.filter(project_manager=user)
    else:
        projects_qs = Project.objects.none()

    if project_id:
        projects_qs = projects_qs.filter(project_id=project_id)

    by_project = list(
        projects_qs.annotate(
            issue_count=Count("issues", distinct=True),
            module_count=Count("issues__component", distinct=True),
        )
        .order_by("project_id")
        .values("project_id", "project_name", "issue_count", "module_count")
    )
    for p in by_project:
        p["density"] = (
            round(p["issue_count"] / p["module_count"], 2)
            if p["module_count"] > 0
            else float(p["issue_count"])
        )

    qs = report_queryset(user, project_id)
    by_module = list(
        qs.exclude(component__isnull=True)
        .exclude(component="")
        .values("component", "project_id")
        .annotate(issue_count=Count("issue_id"))
        .order_by("-issue_count", "component")
    )
    for row in by_module:
        row["module"] = row.pop("component")

    total_issues = qs.count()
    total_modules = (
        qs.exclude(component__isnull=True)
        .exclude(component="")
        .values("component")
        .distinct()
        .count()
    )

    return {
        "by_project": by_project,
        "by_module": by_module,
        "total_issues": total_issues,
        "total_modules": total_modules,
    }


def resolution_time_analytics(user, project_id=None):
    """
    Average resolution time (resolved_date - created_date) in days (M3.3).
    All metrics computed in the database (Avg / DurationField / annotate).

    Returns:
      {
        "overall_avg_days": float,
        "per_project": [{"project_id", "project_name", "avg_days", "resolved_count"}],
      }
    """
    qs = report_queryset(user, project_id)
    resolved_qs = qs.filter(resolved_date__isnull=False)

    expr_dur = ExpressionWrapper(
        F("resolved_date") - F("created_date"), output_field=fields.DurationField()
    )

    overall_res = resolved_qs.annotate(diff=expr_dur).aggregate(avg_diff=Avg("diff"))
    overall_td = overall_res.get("avg_diff")
    overall_avg_days = (
        round(overall_td.total_seconds() / 86400, 2) if overall_td else 0.0
    )

    if user.role == "ADMIN":
        projects_qs = Project.objects.all()
    elif user.role == "PROJECT_MANAGER":
        projects_qs = Project.objects.filter(project_manager=user)
    else:
        projects_qs = Project.objects.none()

    if project_id:
        projects_qs = projects_qs.filter(project_id=project_id)

    per_proj_qs = list(
        resolved_qs.annotate(diff=expr_dur)
        .values("project_id", project_name=F("project__project_name"))
        .annotate(avg_diff=Avg("diff"), resolved_count=Count("issue_id"))
        .order_by("project_id")
    )
    found_map = {row["project_id"]: row for row in per_proj_qs}

    per_project = []
    for proj in projects_qs.order_by("project_id"):
        data = found_map.get(proj.project_id)
        if data and data.get("avg_diff"):
            avg_days = round(data["avg_diff"].total_seconds() / 86400, 2)
            resolved_count = data["resolved_count"]
        else:
            avg_days = 0.0
            resolved_count = 0
        per_project.append(
            {
                "project_id": proj.project_id,
                "project_name": proj.project_name,
                "avg_days": avg_days,
                "resolved_count": resolved_count,
            }
        )

    return {
        "overall_avg_days": overall_avg_days,
        "per_project": per_project,
    }


def status_breakdown_analytics(user, project_id=None):
    """
    Open / closed / pending issue analysis with all 5 statuses (M3.3).
    All metrics computed in the database (counts_by_status).

    Returns:
      {
        "open": int,
        "in_progress": int,
        "testing": int,
        "resolved": int,
        "closed": int,
        "total": int,
      }
    """
    qs = report_queryset(user, project_id)
    by_st = counts_by_status(qs)
    total = qs.count()
    return {
        "open": by_st.get("Open", 0),
        "in_progress": by_st.get("In Progress", 0),
        "testing": by_st.get("Testing", 0),
        "resolved": by_st.get("Resolved", 0),
        "closed": by_st.get("Closed", 0),
        "total": total,
    }


def trends_analytics(user, project_id=None, ref_date=None):
    """
    Defect trend reports for the last 12 months (M3.3).
    All counts computed in the database (TruncMonth / Count).
    Every month is guaranteed present in chronological order (0 when empty).

    Returns:
      {
        "created_per_month": [{"month": "YYYY-MM", "count": int}, ...],
        "resolved_per_month": [{"month": "YYYY-MM", "count": int}, ...],
      }
    """
    if ref_date is None:
        ref_date = date.today()

    year = ref_date.year
    month = ref_date.month
    months = []
    for i in range(11, -1, -1):
        m = month - i
        y = year
        while m <= 0:
            m += 12
            y -= 1
        months.append(f"{y:04d}-{m:02d}")

    start_y, start_m = int(months[0][:4]), int(months[0][5:7])
    start_date = date(start_y, start_m, 1)

    qs = report_queryset(user, project_id)

    created_counts = {
        row["m"].strftime("%Y-%m"): row["count"]
        for row in (
            qs.filter(created_date__gte=start_date)
            .annotate(m=TruncMonth("created_date"))
            .values("m")
            .annotate(count=Count("issue_id"))
            .order_by("m")
        )
        if row.get("m")
    }
    created_per_month = [
        {"month": m, "count": created_counts.get(m, 0)} for m in months
    ]

    resolved_counts = {
        row["m"].strftime("%Y-%m"): row["count"]
        for row in (
            qs.filter(resolved_date__isnull=False, resolved_date__gte=start_date)
            .annotate(m=TruncMonth("resolved_date"))
            .values("m")
            .annotate(count=Count("issue_id"))
            .order_by("m")
        )
        if row.get("m")
    }
    resolved_per_month = [
        {"month": m, "count": resolved_counts.get(m, 0)} for m in months
    ]

    return {
        "created_per_month": created_per_month,
        "resolved_per_month": resolved_per_month,
    }


# ---------------------------------------------------------------------------
# Milestone 3 Day 4: Admin Dashboard & Defect Trend Visualization
# ---------------------------------------------------------------------------

def dashboard_analytics(user, project_id=None):
    """
    Dashboard analytics for ADMIN and PROJECT_MANAGER (M3.4).
    Calculates by_status (5 statuses), by_severity (4 severities), trends (12 months),
    total_issues, total_resolved, and total_open.
    All computed entirely via database aggregations.
    """
    qs = report_queryset(user, project_id)
    by_st = counts_by_status(qs)
    by_sev = counts_by_severity(qs)
    trends = trends_analytics(user, project_id)
    return {
        "by_status": by_st,
        "by_severity": by_sev,
        "trends": trends,
        "total_issues": qs.count(),
        "total_resolved": by_st.get("Resolved", 0),
        "total_open": by_st.get("Open", 0),
    }
def fix_rate_analytics(user, project_id=None):
    """Bug fix rate = (Resolved + Closed) / all issues, in percent (M4 Day 5).

    Reuses status_breakdown_analytics, so the role scope (ADMIN all issues,
    PM managed projects, others empty) stays in one place.
    """

    def _rate(counts):
        total = counts.get("total", 0)
        resolved = counts.get("resolved", 0)
        closed = counts.get("closed", 0)
        fixed = resolved + closed
        return {
            "total": total,
            "resolved": resolved,
            "closed": closed,
            "fixed": fixed,
            "fix_rate_percent": round(fixed * 100.0 / total, 1) if total else 0.0,
        }

    result = {"overall": _rate(status_breakdown_analytics(user, project_id)), "per_project": []}
    if not project_id:
        ids = sorted(set(report_queryset(user).values_list("project", flat=True)))
        for pid in ids:
            row = _rate(status_breakdown_analytics(user, pid))
            row["project_id"] = pid
            result["per_project"].append(row)
    return result