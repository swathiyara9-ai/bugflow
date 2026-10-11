# Phase 1.3 – Dataset Import

> Phase notes for the mentor evaluation. Plain words, based on the real command,
> the real CSV files, and the real test output in this repo.

## 1. Goal (one sentence)

Load the four dataset CSV files (workflow states, users, projects, issues) into
PostgreSQL with a `python manage.py import_dataset` command that is safe to run
more than once.

## 2. What was built (plain words + analogy)

**Analogy:** The database is an empty filing cabinet. This phase is a clerk who
files every record from four paper lists into the right drawer, in the right
order, and — importantly — if you hand the clerk the same lists again, they
**update** the existing records instead of making duplicates. That "safe to run
twice" property is called **idempotent**.

The command `import_dataset`:

- Reads `backend/data/*.csv` (workflow_states, users, projects, issues) using
  `utf-8-sig` so the hidden BOM character at the start of each file is ignored.
- Imports in the safe order **workflow_states → users → projects → issues**,
  because issues point to projects, users, and statuses (parents must exist first).
- Uses `update_or_create` on the text ID, so a second run updates rows and never
  duplicates them.
- Turns blank cells into `NULL`, and converts dates, booleans, integers, and
  floats correctly.
- Sets every imported user's password to `DEMO_PASSWORD` from the environment,
  **hashed** with Django's `set_password` (never stored plain). It does not touch
  the superuser.
- Adds duplicate links (`duplicate_of`) in a second pass, after all issues exist.
- Keeps `sprint_id` as plain text and does **not** import sprints or
  resolution-suggestion files (out of scope for Milestone 1).
- At the end prints row counts, issue counts per status, and one sample login
  email per role (never a password).

## 3. How it works, step by step

```
python manage.py import_dataset
   │
   ▼
open data/*.csv with encoding="utf-8-sig"   (handles the BOM)
   │
   ▼
1) workflow_states.csv ─▶ update_or_create by state_id  (ST-01..ST-05)
2) users.csv           ─▶ update_or_create by user_id   + set_password(DEMO_PASSWORD)
3) projects.csv        ─▶ update_or_create by project_id (FK -> project_manager)
4) issues.csv          ─▶ pass 1: update_or_create by issue_id (status by name, project, creator, assignee)
                          pass 2: fill duplicate_of links (needs every issue to exist first)
   │
   ▼
print row counts (20/8/5/750), status counts, sample email per role
```

## 4. Files created or changed

| File | One-line purpose |
|---|---|
| `backend/core/management/commands/import_dataset.py` | The `import_dataset` command: reads the CSVs and loads them idempotently |
| `backend/core/management/__init__.py`, `commands/__init__.py` | Package markers so Django finds the command |
| `backend/core/tests.py` | 16 automated tests for counts, idempotency, statuses, FK integrity, duplicates, unassigned issues |

## 5. Key concepts (mini glossary for this phase)

- **Idempotent:** running it twice gives the same result (no duplicate rows).
  Achieved with `update_or_create` keyed on the text ID.
- **`utf-8-sig`:** a UTF-8 variant that skips the invisible BOM marker Excel adds
  to CSVs, so the first column name isn't corrupted.
- **Blank cell → `NULL`:** an empty CSV field becomes a database "no value", not
  an empty string.
- **Primary key from the data:** the CSV's own ID (`USR-001`, `BUG-00001`) is the
  key; we never generate a new one.
- **Foreign key by name:** the issue `status` is linked by the status *name*
  ("Open"), because the model uses `to_field="state_name"`.
- **Two-pass duplicate linking:** duplicates point to *other* issues, so we first
  create every issue, then add the links in a second pass.
- **Hashed password:** `set_password` stores a one-way scrambled value; the plain
  demo password is never saved.
- **Synthetic data:** this dataset is made up for the project, not real incidents
  (we say so in docs and demos).

## 6. Commands used and what each does

```powershell
cd s:\bugflow\backend
S:\bugflow\backend\venv\Scripts\python.exe manage.py import_dataset   # load the CSVs into PostgreSQL
S:\bugflow\backend\venv\Scripts\python.exe manage.py import_dataset   # run again to prove idempotency
S:\bugflow\backend\venv\Scripts\python.exe manage.py test            # run the 16 automated tests
```

## 7. How to verify (with the real result)

Both imports below exited with code 0 and printed identical counts. Real output:

```
Importing dataset…
  WorkflowState: 5 rows
  User: 20 rows
  Project: 8 rows
  Issue: 750 rows (20 with duplicate_of)

=== Row counts ===
  WorkflowState : 5
  User          : 20
  Project       : 8
  Issue         : 750

=== Issues per status ===
  Open            114
  In Progress     135
  Testing         66
  Resolved        134
  Closed          301

=== Sample login per role ===
  Admin                alex.morgan@example.org
  Project Manager      jordan.lee@example.org
  Developer            riley.chen@example.org
  Tester               emerson.clark@example.org

Import complete.
```

Running it a second time produced the exact same numbers, which proves the
import is idempotent. (The password is never printed — only sample emails.)

## 8. Tests added (names) and the real result

The 16 tests live in `backend/core/tests.py` (class `ImportDatasetTests`). The
command is run twice in `setUpClass`, so every test sees the idempotent result.

| Test name | What it checks |
|---|---|
| `test_user_count` | 20 users |
| `test_project_count` | 8 projects |
| `test_workflow_state_count` | 5 workflow states |
| `test_issue_count` | 750 issues |
| `test_status_open` / `test_status_in_progress` / `test_status_testing` / `test_status_resolved` / `test_status_closed` | 114 / 135 / 66 / 134 / 301 |
| `test_all_issue_statuses_resolve` | every issue's status FK is valid |
| `test_all_issue_projects_resolve` | every issue's project FK is valid |
| `test_all_issue_created_by_resolve` | every issue's creator FK is valid |
| `test_all_assigned_issues_resolve` | every assignee FK is valid |
| `test_duplicate_of_links_valid` | every `duplicate_of` points to a real issue |
| `test_unassigned_count` | exactly 66 unassigned issues |
| `test_unassigned_all_open` | all unassigned issues are status "Open" |

Real result:

```
Found 16 test(s).
System check identified no issues (0 silenced).
Ran 16 tests in 21.104s

OK
```

## 9. Problems hit and how they were fixed

- **Status stored as a word:** because `Issue.status` links by `state_name`, the
  import writes the status *name* into the `status_id` column (`"Open"`, etc.),
  which the model maps to the right status row.
- **Duplicates point to other issues:** if we linked duplicates while still
  inserting, the target might not exist yet. We fixed this with a second pass
  that fills `duplicate_of` only after every issue row is created.
- **Dates vs `auto_now`:** the original `auto_now` fields would overwrite the
  CSV dates. Phase 1.2's migration `0002` switched them to `default=date.today`,
  so the import can set the true dates and the API still defaults to today.

## 10. Five likely mentor questions (short answers)

1. **Why import workflow states, users, and projects before issues?** Issues
   reference them as foreign keys; a row can't point to something that doesn't
   exist yet, so parents go first.
2. **What does "idempotent" mean here, and why do we care?** Running the import
   again updates the same rows instead of adding duplicates. It means we can
   re-run it safely during development and demos.
3. **Why `utf-8-sig`?** The CSVs have a BOM from Excel; without it, the first
   header gets a hidden character and the read breaks.
4. **Where do the demo passwords come from?** From `DEMO_PASSWORD` in `.env`,
   applied with `set_password` so they're stored hashed. We never print the
   password or open `.env` in code or chat.
5. **Why aren't sprints or resolution suggestions imported?** They are out of
   scope for Milestone 1 (saved for later milestones), so we only keep
   `sprint_id` as plain text.

## 11. What to show in the demo (screenshots to take)

- Terminal showing two `import_dataset` runs with identical counts.
- `manage.py test` output ending in `OK` (16 tests).
- pgAdmin (or psql) showing the `issues_issue` table and a `GROUP BY status`
  query returning 114 / 135 / 66 / 134 / 301.
- The sample-login emails printed by the command (one per role) — **not** any
  password.


