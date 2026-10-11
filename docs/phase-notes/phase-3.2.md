# Phase 3.2 – Assignment & Status Workflow

> Phase notes for the mentor evaluation. Plain words, based on the real files
> and real test output in this repo.

## 1. Goal (one sentence)

Add two actions on an issue — assigning it to a developer and moving it through
the status workflow — with all the rules enforced on the server.

## 2. What was built (plain words + analogy)

**Analogy:** An issue is a package moving along a conveyor belt:
Open → In Progress → Testing → Resolved → Closed. You can only move it one
correct step forward (and a tester can send a "Testing" package back to "In
Progress" if the fix is rejected). **Assigning** is like writing a delivery
driver's name on the box — only a manager (PM) or admin may do that, and the
driver must be an active developer. One guard (the `can_change_status` function)
checks every move, so the rules live in exactly one place.

We added:

- `POST /api/issues/{id}/assign/` with `{"assigned_to": "<user_id>"}` or `null`
  (to unassign). ADMIN/PM only; target must be an **active DEVELOPER**.
- `POST /api/issues/{id}/status/` with `{"status": "<name>"}`. One function
  `can_change_status(user, issue, new_status)` decides everything.
- `docs/postman/BugFlow_M1.postman_collection.json` — a Postman collection
  (login for 4 roles, issues CRUD, assign, status) using variables, no real
  passwords.

The check order in `can_change_status` (important for the demo):
1. Unknown status name -> **400**.
2. Transition not allowed by the workflow -> **400** with a clear message.
3. Role not allowed for that transition -> **403**.

## 3. How it works, step by step

```
Assign (ADMIN/PM):
POST /api/issues/{id}/assign/  {assigned_to}
   |-- null -> unassign (assigned_to = None)
   |-- user_id -> must exist, role DEVELOPER, is_active  (else 400)
   ▼
updated_date = today; save; return issue

Status (any role):
POST /api/issues/{id}/status/  {status}
   |
   ▼
can_change_status(user, issue, new_status):
   1) not a real status name?          -> 400
   2) not a valid workflow transition? -> 400   e.g. Open->Resolved, same status
   3) role can't do this transition?   -> 403   e.g. Developer Testing->Resolved
   |
   ▼ allowed
set status; if new status == Resolved -> resolved_date = today
updated_date = today; save; return issue
```

Allowed transitions (from `prd.md` section 6):
```
Open         -> In Progress
In Progress  -> Testing
Testing      -> Resolved , In Progress   (tester can reject)
Resolved     -> Closed
(Closed and same-status moves are NOT allowed)
```

Role rules:
```
DEVELOPER : only their own issue; only Open->In Progress and In Progress->Testing
TESTER    : only Testing->Resolved and Testing->In Progress
ADMIN/PM  : any allowed transition (incl. Resolved->Closed)
```

## 4. Files created or changed

| File | One-line purpose |
|---|---|
| `backend/issues/services.py` | `can_change_status()` (the single status-rule function) + id helper from 3.1 |
| `backend/issues/views.py` | `IssueAssignView` and `IssueStatusView` |
| `backend/issues/urls.py` | Routes for `issues/<id>/assign/` and `issues/<id>/status/` |
| `docs/postman/BugFlow_M1.postman_collection.json` | Postman collection: 4 role logins + issue CRUD + assign + status |
| `backend/issues/tests.py` | Tests for assignment and every allowed/forbidden transition |

## 5. Key concepts (mini glossary for this phase)

- **Workflow / state machine:** the fixed path an issue follows
  (Open → In Progress → Testing → Resolved → Closed). You can't jump steps.
- **`can_change_status`:** the ONE function that decides if a status change is
  allowed. The view never repeats the rules (rules.md section 4).
- **Transition:** a move from one status to another (e.g. Open → In Progress).
- **400 vs 403 for status:** 400 = the move itself is not a valid workflow step;
  403 = the move is valid but *this role* may not do it.
- **Assign / unassign:** set or clear the developer on an issue. `null` unassigns.
- **`resolved_date`:** set to today the moment an issue becomes Resolved.
- **Postman collection:** a saved set of API calls you can run to demo the app.
  It uses variables (e.g. `{{pmToken}}`) and never stores real passwords.

## 6. Commands used and what each does

```powershell
cd s:\bugflow\backend
S:\bugflow\backend\venv\Scripts\python.exe manage.py test     # run all tests
# Import docs/postman/BugFlow_M1.postman_collection.json into Postman,
# set the demoPassword variable, and run the Login requests, then the others.
```

## 7. How to verify (with the real result)

Full test suite (`manage.py test`) — real result:

```
Ran 94 tests in 111.500s

OK
```

The Postman collection was validated as JSON: **14 requests** (4 logins, create,
list, detail, edit, assign, four status steps, delete).

## 8. Tests added (names) and the real result

In `backend/issues/tests.py` (class `IssueAPITests`).

Assignment:
`test_assign_admin_to_developer_ok`, `test_assign_pm_ok`,
`test_assign_developer_403`, `test_assign_to_non_developer_400`,
`test_assign_to_inactive_developer_400`, `test_assign_unassign_with_null_ok`,
`test_assign_reassign_ok`.

Status (allowed):
`test_developer_open_to_in_progress_ok`, `test_developer_in_progress_to_testing_ok`,
`test_tester_testing_to_resolved_ok_sets_resolved_date`,
`test_tester_testing_to_in_progress_ok`, `test_pm_resolved_to_closed_ok`.

Status (invalid transition -> 400):
`test_open_to_resolved_400`, `test_same_status_400`,
`test_from_closed_anything_400`, `test_resolved_to_in_progress_400`,
`test_unknown_status_name_400`.

Status (role not allowed -> 403) and scoping:
`test_developer_testing_to_resolved_403`, `test_tester_open_to_in_progress_403`,
`test_developer_others_issue_status_404`.

Real result: all pass (see section 7).


## 9. Problems hit and how they were fixed

- **Keeping status rules in one place:** it would be easy to scatter checks in the
  view. We put every rule in `can_change_status()` in `issues/services.py`; the
  view only calls it and returns the (allowed, code, message) it gives back.
- **Order of checks matters for the demo:** we check "is this a valid transition?"
  (400) *before* "is this role allowed?" (403). So an impossible move is always a
  400, and a possible-but-forbidden move is a 403 — matching the phase notes.
- **Developer scoping on status:** the status view looks the issue up through the
  same role-scoped queryset, so a developer changing someone else's issue gets
  404 (not 403), consistent with retrieve.

## 10. Five likely mentor questions (short answers)

1. **Why one function for all status changes?** So the rules are written once and
   can't drift between endpoints — easy to read, easy to test.
2. **Why 400 vs 403 on status?** 400 means the move breaks the workflow (you can't
   go Open → Resolved); 403 means the move is valid but your role isn't allowed to
   make it.
3. **Why can a tester send Testing back to In Progress?** That's "the fix was
   rejected" — the developer needs to rework it (prd.md section 6).
4. **Why only an active developer can be assigned?** So work never sits on a
   disabled account. Inactive/non-developer targets return 400.
5. **What sets `resolved_date`?** The status endpoint, at the moment the issue
   becomes Resolved (only if it wasn't already set).

## 11. What to show in the demo (screenshots to take)

- Run the Postman collection in order: Tester/PM create → PM assigns a Developer →
  Developer In Progress → Testing → Tester Resolved → PM Closed.
- Try Open → Resolved and show **400**; try Developer Testing → Resolved and show
  **403**; try assigning a Tester and show **400**.
- pgAdmin: show the issue's `status` and `resolved_date` columns updated.

