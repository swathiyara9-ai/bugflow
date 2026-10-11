# Phase 1.2 – PostgreSQL + Models

> Phase notes for the mentor evaluation. Plain words, based on the real files in
> this repo. Companion docs: `docs/architecture.md` §4 (table design).

## 1. Goal (one sentence)

Create the four BugFlow database tables — Users, Projects, Workflow States, and
Issues — as Django models, and build them in PostgreSQL with migrations.

## 2. What was built (plain words + analogy)

**Analogy:** Phase 1.1 built the empty shop; Phase 1.2 puts up the shelves and
label cards. A **model** is a Python class that becomes a table. A **migration**
is the instruction sheet that creates that table in the database. A **foreign
key** is a link from one row to a row in another table (like "this issue belongs
to that project").

We created four tables:

- `accounts_user` — one row per person, with a role (Admin / PM / Developer / Tester).
- `projects_project` — one row per software project.
- `issues_workflowstate` — the five statuses: Open, In Progress, Testing, Resolved, Closed.
- `issues_issue` — one row per bug/feature/ticket, linked to a project, a status,
  a creator, and (optionally) an assignee and a duplicate-of issue.

Every table keeps the dataset's **text IDs** (`USR-001`, `PRJ-001`, `ST-01`,
`BUG-00001`) as the primary key — not auto-numbers.

## 3. How it works, step by step

```
models.py (Python classes)          migration file (Python instructions)
   User, Project,                       0001_initial.py: "CREATE TABLE ..."
   WorkflowState, Issue
        │  python manage.py makemigrations ──▶ generates the migration
        │
        │  python manage.py migrate ──▶ PostgreSQL runs it
        ▼
bugflow_db now has 13 tables:
   BugFlow (4):        Django system (9):
   accounts_user       accounts_user_groups, accounts_user_user_permissions
   projects_project    auth_group, auth_group_permissions, auth_permission
   issues_workflowstate  django_admin_log, django_content_type,
   issues_issue           django_migrations, django_session
```

## 4. Files created or changed

| File | One-line purpose |
|---|---|
| `backend/accounts/models.py` | Custom `User` + `UserManager` (defines the users table) |
| `backend/projects/models.py` | `Project` model (the projects table) |
| `backend/issues/models.py` | `WorkflowState` + `Issue` models (the statuses and issues tables) |
| `backend/accounts/migrations/0001_initial.py` | Creates `accounts_user` |
| `backend/projects/migrations/0001_initial.py` | Creates `projects_project` |
| `backend/issues/migrations/0001_initial.py` | Creates `issues_workflowstate` and `issues_issue` |
| `backend/issues/migrations/0002_..._updated_date.py` | Changes created/updated date to default to today (so new API issues get a date) |
| `backend/accounts/admin.py`, `projects/admin.py`, `issues/admin.py` | Register the four models in the Django admin site |

## 5. Key concepts (mini glossary for this phase)

- **Model:** a Python class that becomes a database table. Each attribute is a column.
- **Migration:** a versioned instruction file that tells Django how to create or
  change a table. `makemigrations` writes them; `migrate` runs them.
- **Primary key (PK):** the unique id of a row. We use text IDs from the dataset.
- **Foreign key (FK):** a column that points to a row in another table
  (e.g. `issue.project` → `projects_project`).
- **`on_delete`:** what happens if the linked row is deleted. We use `PROTECT`
  (block the delete so data can't vanish) for project/creator/status, and
  `SET_NULL` (just clear the link) for the optional assignee and duplicate-of.
- **`to_field`:** `Issue.status` points to `WorkflowState.state_name` (the word
  "Open") instead of the numeric id, so an issue stores the readable status name.
- **Index:** a speed-up on a column we filter by a lot (`status`, `priority`,
  `project`, `assigned_to`).
- **Django system tables:** the 9 tables Django creates automatically for auth,
  sessions, admin log, permissions, and its own migration history.

## 6. Commands used and what each does

```powershell
cd s:\bugflow\backend
S:\bugflow\backend\venv\Scripts\python.exe manage.py makemigrations   # write migration files from the models
S:\bugflow\backend\venv\Scripts\python.exe manage.py migrate          # create/alter the real tables in PostgreSQL
S:\bugflow\backend\venv\Scripts\python.exe manage.py createsuperuser  # make one admin login for /admin/
S:\bugflow\backend\venv\Scripts\python.exe manage.py runserver        # start the dev server
```

## 7. How to verify (with the real result)

Open `http://localhost:8000/admin/`, log in, and see the four tables listed
(Users, Projects, Workflow states, Issues).

To confirm the tables really exist in PostgreSQL, we listed them from the
database (read-only). Real result — **13 tables**:

```
TABLE COUNT: 13
  accounts_user
  accounts_user_groups
  accounts_user_user_permissions
  auth_group
  auth_group_permissions
  auth_permission
  django_admin_log
  django_content_type
  django_migrations
  django_session
  issues_issue
  issues_workflowstate
  projects_project
```

That is **4 BugFlow tables** (`accounts_user`, `projects_project`,
`issues_workflowstate`, `issues_issue`) plus **9 Django system tables** (the two
`accounts_user_*` join tables are created automatically for the user's groups
and permissions, plus Django's auth/admin/session/content-type/migration tables).

## 8. Tests added (names) and the real result

No model-specific automated tests were added in Phase 1.2. The tables are
validated indirectly by `manage.py check` and by the Phase 1.3 import tests,
which create and read rows from all four tables. Real `check` result:

```
System check identified no issues (0 silenced).
```

## 9. Problems hit and how they were fixed

- **`status` storing a word, not a number:** the requirement was for issues to
  store "Open"/"In Progress"/etc. We made `Issue.status` a foreign key to
  `WorkflowState` using `to_field="state_name"`, so the column holds the readable
  status word while still being a proper link to the status table.
- **Created/updated dates for new issues:** `auto_now_add`/`auto_now` can't be
  set to a chosen value, which the dataset import needs. We changed them to
  `default=date.today` (migration `0002`), so the API still fills today's date
  but the import can set the real CSV date.

## 10. Five likely mentor questions (short answers)

1. **What is a migration and why do we need it?** It's a versioned recipe that
   turns our Python models into real database tables, so the database can be
   rebuilt the same way on any machine.
2. **Why use text IDs like `BUG-00001` instead of auto-numbers?** Because the
   dataset already uses those IDs and other files reference them; keeping them
   keeps the data consistent and easy to trace.
3. **What is a foreign key, in one line?** A column that points to a row in
   another table (an issue points to its project).
4. **Why `PROTECT` for project but `SET_NULL` for assignee?** A project/creator
   must never disappear while issues reference them (so we block the delete),
   but an assignee can be removed without losing the issue (so we just clear it).
5. **Why did Django create 9 extra tables?** They are Django's built-in tables
   for login sessions, permissions, the admin log, content types, and its own
   migration history — normal for any Django project.

## 11. What to show in the demo (screenshots to take)

- Django admin at `/admin/` with the four BugFlow tables listed.
- pgAdmin (or the table-list output above) showing all 13 tables under `bugflow_db`.
- `manage.py showmigrations` output with `accounts`, `projects`, `issues`
  migrations marked applied (`[X]`).


