# BugFlow – Milestone 2 Architecture (changes on top of Milestone 1)

> Companion to `prd.md` (this folder). The Milestone 1 architecture (`docs/architecture.md`) still applies; this file lists only what is **new or changed**.

---

## 1. Stack

No new major libraries. Django, Django REST Framework, SimpleJWT, django-filter, PostgreSQL, React (Vite), axios, recharts stay. Do not add anything else without asking (file checks use plain Python; no Pillow or python-magic).

## 2. New and changed apps

```
backend/
├── collaboration/   NEW  Comment, Attachment, Activity models + API + log_activity service
├── sprints/         NEW  Sprint model + API + backlog and board endpoints
├── issues/          CHANGED  priority P1-P4, sprint becomes a real foreign key, transitions endpoint,
│                             forward-only workflow, activity logging hooks, modules endpoint
├── core/            CHANGED  import_dataset also loads sprints; permissions reused
└── media/           NEW (git-ignored)  uploaded files, never served publicly
```

Dependency direction (avoid circular imports): `projects` ← `sprints` ← `issues` ← `collaboration`.
`issues/services.py` calls `collaboration.services.log_activity(...)`; import it **inside the functions** (or via a small interface) so models never import each other in a loop.

## 3. Database changes

### 3.1 `issues_issue` changes
| Change | Detail |
|---|---|
| `priority` values | `P0..P3` become `P1..P4` through a reversible data migration (see 3.6) |
| `sprint_id` | Was a plain text column. Becomes a **foreign key** `sprint` → `sprints_sprint` (`null=True`, `on_delete=SET_NULL`, same DB column name `sprint_id`) |
| `component` | Unchanged column; shown as "Affected Module" |

### 3.2 `sprints_sprint` (new)
| Column | Type | Notes |
|---|---|---|
| sprint_id | varchar(20) PK | Dataset IDs like `SP-03-02`. New ones: `SP-<project number 2 digits>-<next sequence 2 digits>` generated on the server (project `PRJ-003`, highest existing sequence 6 → `SP-03-07`) |
| project | FK → Project (PROTECT) | |
| sprint_name | varchar(100) | Unique together with project |
| goal | text, blank | |
| start_date, end_date | date | end_date ≥ start_date |
| status | varchar | `PLANNED`, `ACTIVE`, `COMPLETED` |
| created_by | FK → User, null | |
| created_at | datetime | |

Rules: at most one `ACTIVE` sprint per project; COMPLETED sprints cannot be edited or receive issues.

### 3.3 `collaboration_comment` (new)
`id` (auto), `issue` FK (CASCADE), `author` FK → User (PROTECT), `body` text (1–2000 chars after strip), `created_at`, `updated_at`, `is_edited` bool. Index on (issue, created_at).

### 3.4 `collaboration_attachment` (new)
`id` (auto), `issue` FK (CASCADE), `uploaded_by` FK → User (PROTECT), `file` (FileField, stored as `media/attachments/<issue_id>/<random-uuid>.<ext>`), `original_name` (sanitized, ≤150), `content_type` (from a fixed whitelist, not from the client), `size_bytes`, `description` (≤200, blank), `created_at`.

### 3.5 `collaboration_activity` (new, append-only)
| Column | Notes |
|---|---|
| id | auto |
| issue | FK (CASCADE) |
| actor | FK → User (PROTECT), null allowed only for system/backfill entries |
| action | `CREATED`, `UPDATED`, `ASSIGNED`, `UNASSIGNED`, `STATUS_CHANGED`, `COMMENT_ADDED`, `COMMENT_DELETED`, `ATTACHMENT_ADDED`, `ATTACHMENT_REMOVED`, `SPRINT_ADDED`, `SPRINT_REMOVED` |
| old_value, new_value | short text, nullable |
| message | human-readable sentence built on the server, e.g. `Status changed from Open to In Progress` |
| created_at | datetime (UTC) |

No update or delete endpoints. In the Django admin it is read-only. Index on (issue, created_at).

### 3.6 Migrations (take a backup first!)
1. **Priority conversion** (data migration, reversible): convert in a single `UPDATE ... CASE` statement (or from P3 down to P0) so no value is converted twice. Reverse does the opposite. Also update field choices. Check: P1 26, P2 142, P3 345, P4 237.
2. **Sprint table** created; **sprints loaded** from `backend/data/sprints.csv` (idempotent, `utf-8-sig`) **before** the issue column becomes a foreign key. Implement as: migration A creates the table; a data step loads the 48 rows (a `RunPython` that reads the CSV and skips rows that exist, with a clear error if the file is missing and issues reference sprints); migration B alters `issues.sprint_id` to a foreign key. `import_dataset` also loads sprints (before issues) for fresh databases, still idempotent.
3. **Collaboration tables** created; **backfill**: one `CREATED` activity per existing issue (actor = `created_by`, time = `created_date` at 00:00 UTC, message `Issue created by <name> (backfilled)`). Idempotent.
Never edit a migration that has already been applied.

## 4. Services (business rules in one place each)

| Service | Where | Does |
|---|---|---|
| `log_activity(issue, actor, action, message, old=None, new=None)` | `collaboration/services.py` | Writes one activity row. Called **inside the same database transaction** as the change it records, so a change can never exist without its history |
| `can_change_status(user, issue, new_status)` | `issues/services.py` | Forward-only transitions + role rules; returns an allowed/denied result with the exact message and HTTP code (400/403) |
| `allowed_next_statuses(user, issue)` | `issues/services.py` | Used by the transitions endpoint |
| `change_status(user, issue, new_status)` | `issues/services.py` | Validates, updates status, runs automation (Resolved → `resolved_date`, `resolution_time_hours`), logs |
| `assign_to_sprint / remove_from_sprint / complete_sprint` | `sprints/services.py` | Same-project check, status checks, logging; `complete_sprint` returns unfinished issues to the backlog |
| `validate_attachment(file)` | `collaboration/services.py` | Extension whitelist, size ≤ 5 MB, content signature check, per-issue count ≤ 10 |

Board columns mapping lives in **one** constant on the server (`To Do: Open`, `In Progress: In Progress, Testing`, `Done: Resolved, Closed`); the board endpoint returns the grouped columns so the frontend never duplicates it.

## 5. API additions and changes (all under `/api/`, all require login unless stated)

| Method and path | Purpose | Who |
|---|---|---|
| GET `issues/modules/?project=<id>` | Distinct module names for suggestions | any |
| GET `issues/{id}/transitions/` | `{current, allowed:[...]}` for the current user | any who can see the issue |
| POST `issues/{id}/status/` | Same as Milestone 1, now forward-only with clearer messages and automation | per rules |
| GET/POST `issues/{id}/comments/` | List (paginated, oldest first) / add | who can see the issue |
| PATCH/DELETE `issues/{id}/comments/{cid}/` | Edit own / delete (own, or ADMIN/PM) | see PRD §9 |
| GET/POST `issues/{id}/attachments/` | List / upload (multipart: `file`, `description`) | who can see the issue |
| GET `issues/{id}/attachments/{aid}/download/` | Download (checks permission; fixed content type; `Content-Disposition: attachment`; `X-Content-Type-Options: nosniff`) | who can see the issue |
| DELETE `issues/{id}/attachments/{aid}/` | Delete | uploader, ADMIN, PM |
| GET `issues/{id}/activity/` | Timeline, newest first, paginated | who can see the issue |
| GET/POST `sprints/` | List (`?project=&status=`) / create | read: all (scoped); write: ADMIN, PM (managed projects) |
| GET/PATCH/DELETE `sprints/{id}/` | Detail with summary / edit (not COMPLETED) / delete (PLANNED and empty) | as above |
| POST `sprints/{id}/start/`, `sprints/{id}/complete/` | Lifecycle | ADMIN, PM |
| GET `sprints/{id}/board/` | `{sprint, summary:{total, completed, in_progress, remaining}, columns:{todo:[], in_progress:[], done:[]}}` | scoped |
| POST `sprints/{id}/assign-issues/` | `{"issue_ids":[...]}` | ADMIN, PM |
| POST `sprints/{id}/remove-issues/` | `{"issue_ids":[...]}` back to backlog | ADMIN, PM |
| GET `backlog/?project=<id>&search=` | Backlog issues (definition in PRD decision 4), paginated | ADMIN, PM |

Changed: `GET /issues/` gains filters `module` (contains) and keeps all M1 filters; priority filter and serializer use P1–P4; the serializer adds `priority_label` (Critical/High/Medium/Low), `priority_meaning` (Fix immediately, Fix soon, Fix when possible, Low priority), `sprint` (id) and `sprint_name`, `module` (alias of `component`).

Error format is unchanged: `{"detail": "..."}` or field errors. Status codes: 400 validation or invalid transition, 401, 403, 404 (also for issues a developer cannot see), 413 or 400 for oversize files (pick one and document it).

## 6. File storage and upload security

- `MEDIA_ROOT = backend/media/` (git-ignored). **Do not add a public `MEDIA_URL` route.** Files are only served by the download endpoint.
- Disk name is a random UUID plus the validated extension; the original name is kept only in the database (sanitized: no path parts, no control characters, length-limited) and sent back only inside `Content-Disposition`.
- Validation: extension in `png, jpg, jpeg, pdf, txt, log`; size ≤ 5 MB; signature check (PNG `89 50 4E 47`, JPEG `FF D8 FF`, PDF `%PDF-`; txt/log must contain no NUL bytes and decode as UTF-8 text). Mismatch → 400.
- Response content type comes from the whitelist, not from the uploaded file or the client. No HTML, SVG or script types are ever allowed.
- Deleting an attachment (or an issue) removes the database row, then the file from disk after the transaction commits (`transaction.on_commit`); a failed upload never leaves an orphan file or row.
- Frontend downloads through the API client as a blob (the token is needed), as with the CSV export.

## 7. Frontend changes

```
frontend/src/
├── components/   PriorityBadge (P1-P4 + tooltip), SeverityBadge, TypeBadge, ModuleCombobox,
│                 StatusStepper, StatusPanel (dropdown + green/red result boxes),
│                 CommentsTab, AttachmentsTab, ActivityTimeline, SprintCard, BoardColumn
├── pages/        IssueDetails (tabs: Details, Comments, Attachments, Activity History),
│                 Sprints (list + create sprint), SprintBoard, Backlog
├── utils/        statusRules.js is REMOVED/replaced by the server's transitions endpoint
```

- Menus: ADMIN adds **Sprints** and **Backlog**; PM replaces the placeholder Sprints and adds **Backlog**; DEVELOPER and TESTER get **Sprints** (read-only board). The M1 "Comments" placeholder item is removed (comments live on the issue page). Settings stays a placeholder.
- Issue details uses tabs; counts in tab labels (Comments (3), Attachments (2)).
- All user text (comments, descriptions, file names) is rendered as text by React; **never** use `dangerouslySetInnerHTML`.
- Timestamps are shown in the user's local time, with the full date and time on hover.

## 8. Sample activity messages (server-built)

`Issue created by Sarah Tester` · `Updated severity High → Critical, priority P2 → P1` · `Assigned to Raj Developer` · `Unassigned` · `Status changed from Open to In Progress` · `Comment added` · `Attachment added: login_error.png` · `Added to sprint Sprint 7` · `Removed from sprint Sprint 7 (sprint completed)`

## 9. Known limits (state honestly in docs)

- Day-level precision for `resolution_time_hours` (issues store dates, not times).
- Plain-text comments only; no replies, formatting, notifications or Related Issues.
- No drag-and-drop; no burndown charts.
- Resolved/Closed remain final; there is no reopen flow, and a failed test cannot send an issue back (strict forward-only workflow, per the mentor's document).
- Local disk storage for attachments (not cloud storage).
