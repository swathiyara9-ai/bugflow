"""
Business rules for the issues app.

Two things live here so the views stay small and the rules are in ONE place
(rules.md section 4):

1. generate_next_issue_id()  -> the next BUG-xxxxx id.
2. can_change_status(user, issue, new_status) -> the ONLY place that decides
   whether a status change is allowed. The status view calls it and never
   repeats the rules.
"""

from django.db import IntegrityError, transaction

from .models import Issue, WorkflowState

# --------------------------------------------------------------------------
# Issue id generation
# --------------------------------------------------------------------------

def _highest_bug_number():
    """Return the highest number used in a BUG-xxxxx id (0 if none)."""
    highest = 0
    for issue_id in Issue.objects.filter(issue_id__startswith="BUG-").values_list(
        "issue_id", flat=True
    ):
        try:
            num = int(issue_id.split("-")[1])
        except (IndexError, ValueError):
            continue
        if num > highest:
            highest = num
    return highest


def create_issue_with_next_id(**fields):
    """
    Create an Issue, generating the next BUG-xxxxx id.

    Safe against duplicates: we compute the next number, try to insert inside a
    transaction, and if another request grabbed the same id at the same moment
    (IntegrityError) we recompute and retry a few times.
    """
    last_error = None
    for _ in range(5):
        candidate = f"BUG-{_highest_bug_number() + 1:05d}"
        try:
            with transaction.atomic():
                return Issue.objects.create(issue_id=candidate, **fields)
        except IntegrityError as exc:  # someone else took this id; try the next
            last_error = exc
            continue
    # If we somehow still failed, surface the error instead of silently dropping.
    raise last_error if last_error else RuntimeError("Could not generate an issue id.")


# --------------------------------------------------------------------------
# Status workflow rules
# --------------------------------------------------------------------------

# Allowed workflow transitions (independent of role). Anything not here is a
# 400. Closed and same-status moves are intentionally absent (prd.md section 6).
ALLOWED_TRANSITIONS = {
    "Open": {"In Progress"},
    "In Progress": {"Testing"},
    "Testing": {"Resolved"},
    "Resolved": {"Closed"},
    "Closed": set(),
}

# Which (current -> new) pairs each role may perform, beyond admin/PM (who may
# do any allowed transition). DEVELOPER also needs to own the issue.
DEVELOPER_TRANSITIONS = {("Open", "In Progress"), ("In Progress", "Testing")}
TESTER_TRANSITIONS = {("Testing", "Resolved")}


def can_change_status(user, issue, new_status):
    """
    Decide whether `user` may move `issue` to `new_status`.

    Returns a tuple (allowed, http_status, message):
      - allowed True  -> proceed (http_status/message unused).
      - allowed False -> the view returns http_status with message.

    Check order matters (prd.md section 6 / phase 3.2):
      1) unknown status name          -> 400
      2) transition not in workflow   -> 400
      3) role not allowed             -> 403
    """
    current = issue.status.state_name

    # 1) Unknown status name.
    if not WorkflowState.objects.filter(state_name=new_status).exists():
        return False, 400, f"'{new_status}' is not a valid status."

    # 2) Is this a valid workflow transition at all?
    if new_status not in ALLOWED_TRANSITIONS.get(current, set()):
        # Closed -> Open: "There is no next status."
        if current == "Closed" and new_status == "Open":
            return False, 400, "Invalid transition: you cannot move an issue from Closed to Open. There is no next status."
        # Testing -> In Progress: removed from workflow
        return False, 400, f"Invalid transition: you cannot move an issue from '{current}' to '{new_status}'. Next allowed status: Resolved."

    # 3) Is this role allowed to make THIS transition?
    role = user.role
    if role in ("ADMIN", "PROJECT_MANAGER"):
        return True, 200, ""

    if role == "DEVELOPER":
        # Only their own assigned issue (queryset scoping also enforces this),
        # and only these two transitions.
        if issue.assigned_to_id != user.user_id:
            return False, 403, "You can only change status on issues assigned to you."
        if (current, new_status) not in DEVELOPER_TRANSITIONS:
            return False, 403, "Your role (DEVELOPER) cannot move an issue from Testing to Resolved."

    if role == "TESTER":
        if (current, new_status) not in TESTER_TRANSITIONS:
            return False, 403, "Your role (TESTER) cannot move an issue from Testing to In Progress."

    return True, 200, ""
def allowed_next_statuses(user, issue):
    """Return the list of statuses the current user may move this issue to.

    Role-aware; empty list when none apply. Same visibility scoping as issues:
    a developer on an unassigned issue returns 404 (caller must check).
    """
    current = issue.status.state_name
    role = user.role

    allowed = set()

    if role in ("ADMIN", "PROJECT_MANAGER"):
        allowed = set(ALLOWED_TRANSITIONS.get(current, set()))
    elif role == "DEVELOPER":
        if issue.assigned_to_id == user.user_id:
            allowed = {
                s for s in ALLOWED_TRANSITIONS.get(current, set())
                if (current, s) in DEVELOPER_TRANSITIONS
            }
    elif role == "TESTER":
        allowed = {
            s for s in ALLOWED_TRANSITIONS.get(current, set())
            if (current, s) in TESTER_TRANSITIONS
        }

    return list(allowed)


def change_status(user, issue, new_status):
    """Validate, update status, run automation, and log STATUS_CHANGED.

    Must be called inside ``transaction.atomic()``.

    Automation when new status is Resolved:
      - resolved_date = today
      - resolution_time_hours = (resolved_date - created_date).days * 24
      (day-level precision; Closed leaves those fields unchanged)

    A rejected change writes nothing – the caller must handle the rollback.

    Returns (success: bool, message: str).
    """
    from collaboration.services import log_activity  # late import to avoid circular deps

    current = issue.status.state_name

    # --- Validation phase (same rules as can_change_status) ---
    if not WorkflowState.objects.filter(state_name=new_status).exists():
        return False, f"'{new_status}' is not a valid status."

    if new_status not in ALLOWED_TRANSITIONS.get(current, set()):
        if current == "Closed" and new_status == "Open":
            return False, "Invalid transition: you cannot move an issue from Closed to Open. There is no next status."
        return False, f"Invalid transition: you cannot move an issue from '{current}' to '{new_status}'. Next allowed status: Resolved."

    # ADMIN/PM can do any allowed transition
    role = user.role
    if role not in ("ADMIN", "PROJECT_MANAGER"):
        if role == "DEVELOPER":
            if issue.assigned_to_id != user.user_id:
                return False, "You can only change status on issues assigned to you."
            if (current, new_status) not in DEVELOPER_TRANSITIONS:
                return False, "Your role (DEVELOPER) cannot move an issue from Testing to Resolved."
        if role == "TESTER":
            if (current, new_status) not in TESTER_TRANSITIONS:
                return False, "Your role (TESTER) cannot move an issue from Testing to In Progress."

    # --- Update phase ---
    old_status = current
    issue.status = WorkflowState.objects.get(state_name=new_status)
    issue.updated_date = timezone.now().date()

    if new_status == "Resolved":
        # Set resolved_date the moment the issue becomes Resolved.
        issue.resolved_date = timezone.now().date()
        # Day-level precision: (today - created_date).days * 24 hours
        resolution_days = (issue.resolved_date - issue.created_date).days
        issue.resolution_time_hours = resolution_days * 24
    # If new_status is "Closed", resolved_date and resolution_time_hours
    # remain exactly as they were (when it turned Resolved).

    issue.save()

    # --- Logging phase ---
    log_activity(
        issue=issue,
        actor=user,
        action="STATUS_CHANGED",
        message=f"Status changed from {old_status} to {new_status}",
        old_value=old_status,
        new_value=new_status,
    )

    return True, ""
 
 