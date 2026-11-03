"""
Business logic and services for the sprints app (architecture.md §4, §5).
"""

import re
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from issues.models import Issue
from issues.serializers import PRIORITY_LABELS
from .constants import BOARD_COLUMNS
from .models import Sprint


def check_sprint_manage_permission(user, sprint_or_project):
    """
    Verify that the user can manage this sprint or project.
    ADMIN: any project.
    PROJECT_MANAGER: only projects they manage.
    Others: PermissionDenied.
    """
    if not user or not user.is_authenticated:
        raise PermissionDenied("Authentication required.")
    if user.role == "ADMIN":
        return
    if user.role == "PROJECT_MANAGER":
        project = getattr(sprint_or_project, "project", sprint_or_project)
        if project.project_manager_id == user.user_id:
            return
        raise PermissionDenied("You can only manage sprints for projects you manage.")
    raise PermissionDenied("Only Admin and Project Managers can manage sprints.")


def generate_sprint_id(project_id):
    """
    Generate next sprint ID: SP-<project number 2 digits>-<next sequence 2 digits>.
    Example: PRJ-003 with highest sequence 6 -> SP-03-07.
    """
    match = re.search(r"\d+", str(project_id))
    proj_num = int(match.group()) if match else 1
    prefix = f"SP-{proj_num:02d}-"

    existing_ids = Sprint.objects.filter(sprint_id__startswith=prefix).values_list("sprint_id", flat=True)
    max_seq = 0
    for sid in existing_ids:
        parts = sid.split("-")
        if len(parts) == 3 and parts[2].isdigit():
            max_seq = max(max_seq, int(parts[2]))

    next_seq = max_seq + 1
    return f"{prefix}{next_seq:02d}"


def get_sprint_summary(sprint, user=None):
    """
    Return issue count summary {total, completed, in_progress, remaining}.
    Scoped to assigned issues if user is a DEVELOPER.
    """
    qs = sprint.issues.all()
    if user and getattr(user, "role", None) == "DEVELOPER":
        qs = qs.filter(assigned_to=user)

    total = qs.count()
    completed = qs.filter(status_id__in=["Resolved", "Closed"]).count()
    in_progress = qs.filter(status_id__in=["In Progress", "Testing"]).count()
    remaining = qs.filter(status_id="Open").count()

    return {
        "total": total,
        "completed": completed,
        "in_progress": in_progress,
        "remaining": remaining,
    }


def get_sprint_board(sprint, user=None):
    """
    Build board response with columns {todo, in_progress, done} and summary.
    Scoped to assigned issues if user is a DEVELOPER.
    """
    qs = (
        sprint.issues.select_related("project", "assigned_to")
        .order_by("-updated_date", "issue_id")
    )
    if user and getattr(user, "role", None) == "DEVELOPER":
        qs = qs.filter(assigned_to=user)

    columns = {col_key: [] for col_key in BOARD_COLUMNS}
    for issue in qs:
        card = {
            "issue_id": issue.issue_id,
            "title": issue.title,
            "issue_type": issue.issue_type,
            "severity": issue.severity,
            "priority": issue.priority,
            "priority_label": PRIORITY_LABELS.get(issue.priority, issue.priority),
            "status": issue.status_id,
            "assigned_to_name": issue.assigned_to.display_name if issue.assigned_to else None,
            "module": issue.component,
            "updated_date": str(issue.updated_date),
        }
        for col_key, statuses in BOARD_COLUMNS.items():
            if issue.status_id in statuses:
                columns[col_key].append(card)
                break

    summary = get_sprint_summary(sprint, user)
    return {
        "summary": summary,
        "columns": columns,
    }


def start_sprint(user, sprint):
    """
    Start a planned sprint. Only one ACTIVE sprint per project allowed.
    """
    check_sprint_manage_permission(user, sprint)
    if sprint.status != Sprint.Status.PLANNED:
        raise ValidationError({"status": [f"Cannot start sprint with status '{sprint.status}'."]})

    active_exists = (
        Sprint.objects.filter(project=sprint.project, status=Sprint.Status.ACTIVE)
        .exclude(pk=sprint.pk)
        .exists()
    )
    if active_exists:
        raise ValidationError({"detail": "Another sprint in this project is already active."})

    sprint.status = Sprint.Status.ACTIVE
    sprint.save(update_fields=["status"])
    return sprint


def complete_sprint(user, sprint):
    """
    Complete an active sprint.
    Unfinished issues (not Resolved/Closed) return to backlog automatically.
    Done issues stay in sprint.
    Logs activity for each removed issue.
    """
    check_sprint_manage_permission(user, sprint)
    if sprint.status == Sprint.Status.COMPLETED:
        raise ValidationError({"detail": "Sprint is already completed."})

    from collaboration.services import log_activity

    with transaction.atomic():
        sprint.status = Sprint.Status.COMPLETED
        sprint.save(update_fields=["status"])

        # Unfinished issues: status not Resolved and not Closed
        unfinished_issues = sprint.issues.exclude(status_id__in=["Resolved", "Closed"])
        for issue in unfinished_issues:
            issue.sprint = None
            issue.save(update_fields=["sprint", "updated_date"])
            log_activity(
                issue,
                user,
                "SPRINT_REMOVED",
                f"Removed from sprint {sprint.sprint_name} (sprint completed)",
            )

    return sprint


def assign_issues_to_sprint(user, sprint, issue_ids):
    """
    Bulk assign issues to sprint.
    - Sprint must not be COMPLETED
    - Issues must belong to the sprint's project
    - Issues must not be Resolved or Closed
    - Logs SPRINT_ADDED in the same transaction
    """
    check_sprint_manage_permission(user, sprint)
    if sprint.status == Sprint.Status.COMPLETED:
        raise ValidationError({"detail": "Cannot add issues to a completed sprint."})

    if not issue_ids:
        return []

    from collaboration.services import log_activity

    with transaction.atomic():
        issues = list(Issue.objects.filter(issue_id__in=issue_ids).select_related("project"))
        if len(issues) != len(set(issue_ids)):
            found_ids = {i.issue_id for i in issues}
            missing = set(issue_ids) - found_ids
            raise ValidationError({"detail": f"Issues not found: {', '.join(missing)}"})

        for issue in issues:
            if issue.project_id != sprint.project_id:
                raise ValidationError(
                    {"detail": f"Issue {issue.issue_id} does not belong to project {sprint.project_id}."}
                )
            if issue.status_id in ["Resolved", "Closed"]:
                raise ValidationError(
                    {"detail": f"Cannot assign resolved or closed issue {issue.issue_id} to a sprint."}
                )

        assigned = []
        for issue in issues:
            issue.sprint = sprint
            issue.save(update_fields=["sprint", "updated_date"])
            log_activity(
                issue,
                user,
                "SPRINT_ADDED",
                f"Added to sprint {sprint.sprint_name}",
            )
            assigned.append(issue)

    return assigned


def remove_issues_from_sprint(user, sprint, issue_ids):
    """
    Bulk remove issues from sprint back to backlog.
    - Sprint must not be COMPLETED
    - Issues must be in this sprint
    - Logs SPRINT_REMOVED in the same transaction
    """
    check_sprint_manage_permission(user, sprint)
    if sprint.status == Sprint.Status.COMPLETED:
        raise ValidationError({"detail": "Cannot remove issues from a completed sprint."})

    if not issue_ids:
        return []

    from collaboration.services import log_activity

    with transaction.atomic():
        issues = list(sprint.issues.filter(issue_id__in=issue_ids))
        for issue in issues:
            issue.sprint = None
            issue.save(update_fields=["sprint", "updated_date"])
            log_activity(
                issue,
                user,
                "SPRINT_REMOVED",
                f"Removed from sprint {sprint.sprint_name}",
            )

    return issues

