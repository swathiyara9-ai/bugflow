# Phase 3.1 – Issue CRUD API

> Phase notes for the mentor evaluation. Plain words, based on the real files
> and real test output in this repo. Companion docs: `docs/architecture.md` §6.

## 1. Goal (one sentence)

Add the backend API to create, list, view, edit, and delete issues — with the
right people allowed to do each thing — plus read-only project and
workflow-state lists.

## 2. What was built (plain words + analogy)

**Analogy:** Issues are tickets in a real help desk. This phase builds the
ticket drawer and the rules for who may touch a ticket: anyone on the team can
look at tickets (a Developer only sees tickets given to them), Testers/PMs/admins
can file new ones, and only admins and PMs may throw a ticket away. One clerk
(the **serializer**) checks that each ticket has all its required boxes filled
before it goes in the drawer.

We added these endpoints (all under `/api/`):

- `GET/POST /api/issues/` — list (paginated, newest first) and create.
- `GET/PATCH/DELETE /api/issues/{issue_id}/` — view, edit, delete.
- `GET /api/workflow-states/` — the status list for dropdowns (any login).
- `GET/POST /api/projects/` and `GET/PATCH /api/projects/{id}/` — read for all,
  write for ADMIN/PM.

Key rules enforced on the server (prd.md section 5):
- **Create** is ADMIN/PM/TESTER; DEVELOPER gets 403.
- **List/retrieve**: ADMIN/PM/TESTER see all; DEVELOPER sees only issues
  assigned to them (someone else's issue -> 404).
- **Edit (PATCH)**: ADMIN/PM any; a TESTER only issues they created; DEVELOPER 403.
- **Delete**: ADMIN/PM only.
- New issues always start **Open**, `created_by` is the logged-in user, and the
  server generates the id `BUG-xxxxx` (next number after the highest existing).

## 3. How it works, step by step

```
POST /api/issues/  (Admin/PM/Tester token)
   |
   ▼
IssueSerializer.is_valid()      required fields + valid choices (400 if wrong)
   |
   ▼
create_issue_with_next_id()     next BUG-xxxxx (transaction + retry = safe)
   status = Open, created_by = me, dates = today
   |
   ▼
201  {issue_id, title, ..., project_name, status:"Open", priority_label:"High", ...}

GET /api/issues/  (any token)
   |
   ▼
_scoped_queryset(user)          DEVELOPER -> only assigned; others -> all
   select_related(status, project, assigned_to, created_by)  -> fast queries
   paginate 20
   |
   ▼
200  {count, next, previous, results:[...]}

PATCH /api/issues/{id}/         status/assigned_to are read-only -> ignored
   |  (role + ownership checked in the view; updated_date set to today)
   ▼
200  updated issue

DELETE /api/issues/{id}/        ADMIN/PM only  ->  204
```

## 4. Files created or changed

| File | One-line purpose |
|---|---|
| `backend/issues/serializers.py` | `IssueSerializer` (validates input, adds `project_name`, `assigned_to_name`, `created_by_name`, `status`, `priority_label`); `WorkflowStateSerializer` |
| `backend/issues/services.py` | Business rules in one place: `create_issue_with_next_id()` (safe id) and later `can_change_status()` |
| `backend/issues/views.py` | Issue list/create/detail views + developer scoping helper |
| `backend/issues/urls.py` | Routes for `issues/`, `issues/<id>/`, and (phase 3.2) assign/status |
| `backend/projects/serializers.py` | `ProjectSerializer` with `project_manager_name` |
| `backend/projects/views.py` | Project list/create/detail (read all, write ADMIN/PM) + next `PRJ-xxx` id |
| `backend/projects/urls.py` | Routes for `projects/` and `projects/<id>/` |
| `backend/core/urls.py` | Includes the new `issues.urls` and `projects.urls` under `/api/` |
| `backend/core/permissions.py` | Added a small `OrPermission` helper (OR of permission classes) |
| `backend/issues/tests.py` / `backend/projects/tests.py` | Automated tests for CRUD, roles, id generation, scoping |

## 5. Key concepts (mini glossary for this phase)

- **CRUD:** Create, Read, Update, Delete — the four basic operations on a row.
- **Serializer:** checks incoming JSON (required fields, valid choices) and
  shapes the response. It can also add read-only "extra" fields for the UI.
- **Primary key from the data:** the issue keeps its own text id (`BUG-00001`),
  and new issues get the next `BUG-xxxxx`.
- **`select_related`:** fetch related rows (project, status, user) in the same
  query, so a 20-row list doesn't cause 20+ extra queries.
- **Queryset scoping:** a rule in `get_queryset` so a DEVELOPER only ever sees
  their assigned issues — enforced on the server, not just hidden in the UI.
- **Read-only fields:** fields a client cannot set via PATCH (status, assignee,
  creator, ids, dates). Status and assignee change through their own endpoints.
- **Pagination:** the list returns 20 rows per page (`count`, `results`, ...).
- **`OrPermission`:** combines two permission checks so "PM **or** Tester" is
  allowed (built because DRF permissions can't be joined with `|`).

## 6. Commands used and what each does

```powershell
cd s:\bugflow\backend
S:\bugflow\backend\venv\Scripts\python.exe manage.py check    # validate wiring
S:\bugflow\backend\venv\Scripts\python.exe manage.py test     # run all tests
```

## 7. How to verify (with the real result)

`manage.py check`:

```
System check identified no issues (0 silenced).
```

Full test suite (`manage.py test`) — real result:

```
Ran 94 tests in 111.500s

OK
```

(The `issues` + `projects` apps alone: `Ran 49 tests ... OK`.)

## 8. Tests added (names) and the real result

In `backend/issues/tests.py` (class `IssueAPITests`) and `backend/projects/tests.py`.

Issue create / id / list / retrieve:
`test_create_as_tester_ok`, `test_create_as_admin_and_pm_ok`,
`test_create_as_developer_403`, `test_create_without_token_401`,
`test_create_missing_required_field_400`, `test_create_invalid_choice_400`,
`test_create_id_generation_after_highest` (BUG-00750 -> BUG-00751),
`test_two_creations_get_different_ids`, `test_list_paginated_20`,
`test_list_admin_sees_all`, `test_list_developer_scoped_to_assigned`,
`test_retrieve_admin_ok`, `test_retrieve_developer_own_ok`,
`test_retrieve_developer_others_404`.

Issue edit / delete:
`test_patch_admin_ok_updates_updated_date`, `test_patch_pm_ok`,
`test_patch_tester_own_ok`, `test_patch_tester_others_403`,
`test_patch_developer_403`, `test_patch_ignores_status_and_assigned_to`,
`test_delete_admin_ok`, `test_delete_pm_ok`, `test_delete_tester_403`,
`test_delete_developer_403`.

Projects / workflow states (`ProjectAPITests`):
`test_list_any_logged_in_user`, `test_list_no_token_401`,
`test_create_admin_and_pm_ok`, `test_create_developer_and_tester_403`,
`test_workflow_states_list_any_logged_in_user`.

Real result: all pass (see section 7).


## 9. Problems hit and how they were fixed

- **`|` between permission classes failed:** DRF permission objects don't support
  `IsAdminOrPM() | IsTester()`. Fixed by adding a tiny `OrPermission` wrapper in
  `core/permissions.py` that passes if any inner permission passes.
- **Creating a project crashed (duplicate empty key):** `project_id` is a text
  primary key with no default, so creating a project with no id tried to save an
  empty id and the second create collided. Fixed by generating the next
  `PRJ-xxx` in the view (like issues), with a retry on collision.
- **A test wrongly expected `updated_date` to change:** the test fixture already
  used today's date, so editing to "today" kept it the same. The rule is "set to
  today on edit", not "must differ". Fixed the test to start from an old date
  (2020-01-01) and then check it becomes today.

## 10. Five likely mentor questions (short answers)

1. **Why does a Developer get 404 (not 403) for someone else's issue?** Because we
   filter the queryset to their assigned issues, so that issue simply doesn't
   exist *for them*. 404 also avoids leaking that the issue exists.
2. **Why can't you change status through the normal edit (PATCH)?** Status has
   strict workflow rules, so it has its own endpoint (phase 3.2) with a single
   rule function. PATCH only edits plain details.
3. **Why generate the issue id on the server?** So ids are unique and in order
   (BUG-00751). The retry inside a transaction protects against two people
   creating an issue at the same moment.
4. **What is `select_related` for?** It loads the related project/status/user in
   the same SQL query, keeping the list fast instead of running one query per row.
5. **Who can delete an issue?** Only ADMIN and PROJECT_MANAGER. Testers and
   Developers get 403.

## 11. What to show in the demo (screenshots to take)

- Postman: create an issue as Tester -> 201 with `status: "Open"` and a new
  `BUG-xxxxx` id.
- Postman: the same create as Developer -> 403.
- Postman: list issues; then log in as Developer and show only their issues.
- Postman: PATCH an issue as Admin -> 200; try PATCH as Developer -> 403.
- Postman: DELETE as PM -> 204; try as Tester -> 403.
- pgAdmin: the new row appears in `issues_issue`.

