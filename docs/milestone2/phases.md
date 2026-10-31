# BugFlow – Milestone 2 Build Phases

> Same method as Milestone 1: **one chunk at a time**. Each chunk has a goal, a Cline prompt (paste into a **new task**, **Plan** mode first, read the plan, then **Act**), and a checkpoint. Put these files in `docs/milestone2/`.
> Backend chunks come before their frontend chunks, so the screens always use real endpoints.

**Standard first line of every Cline prompt:**
```
Read @/docs/milestone2/prd.md, @/docs/milestone2/architecture.md, @/docs/milestone2/rules.md, @/docs/rules.md, @/docs/milestone2/phases.md and @/.clinerules. Follow them strictly. Work only on the chunk below, then stop and give me the report from rules.md section 3. Also write docs/phase-notes/m2-<chunk number>.md as required. Do not open or print any .env file. Verify with python manage.py test only; never change real data and never run migrate on the real database yourself.
```

**Daily evidence (every day):** commit and push, screenshots, short entry in `docs/milestone2/daily-progress.md`.

---

## Phase M2-0 – Prerequisites (before Day 1, about 15 minutes)

**1. Make sure Milestone 1 is safe and tagged:**
```powershell
cd S:\bugflow
git status
git add .
git commit -m "Milestone 1 final"
git tag -a milestone-1 -m "BugFlow Milestone 1 complete"
git push
git push --tags
```
(If the tag already exists, skip the tag lines.)

**2. Create the Milestone 2 branch:**
```powershell
git checkout -b milestone-2
```

**3. Copy the Milestone 2 docs into the repo:** put the six files in `S:\bugflow\docs\milestone2\` (`prd.md`, `architecture.md`, `rules.md`, `phases.md`, `test-cases.md`, `daily-progress.md`).

**4. Back up the database (do not skip):**
```powershell
mkdir S:\bugflow\backup
& "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" -U postgres -h localhost -d bugflow_db -F c -f S:\bugflow\backup\bugflow_m1.dump
dir S:\bugflow\backup
```
Type your PostgreSQL password when asked. The file should be a few hundred KB or more. To roll back later (only if needed): `pg_restore -U postgres -h localhost -d bugflow_db --clean --if-exists S:\bugflow\backup\bugflow_m1.dump`.

**5. Update `.gitignore` and `.clinerules`:**
```powershell
Add-Content S:\bugflow\.gitignore "`nbackup/`nbackend/media/"
notepad S:\bugflow\.clinerules
```
Add these lines to the end of `.clinerules` and save:
```
Milestone 2 is in progress. Also read docs/milestone2/prd.md, architecture.md and rules.md before any task. Phases are in docs/milestone2/phases.md.
Never run migrate on the real database unless the phase says so and I have confirmed the backup. Show the migration plan before writing a migration.
All Milestone 1 behavior must keep working; run the full test suite at every checkpoint.
```

**6. Make sure the baseline is clean:** the dashboard shows 750 issues (delete leftover test issues), the backend and frontend run, and `python manage.py test` ends in `OK`.

**Checkpoint:** branch `milestone-2` is active (`git branch`), the dump exists, the docs are in place.

---

# DAY 1 – Classification and Prioritization

## Chunk M2.1 – Backend: priority P1–P4, affected module, filters

**Goal:** priorities become P1–P4 in the data and the API; the Affected Module works end to end; filters and a modules endpoint exist.
**Understand:** a *data migration* changes existing rows safely; reversible means we can undo it.

Prompt (Plan mode first; the plan must include the migration plan):
```
[standard first line]  Chunk number: M2.1

CHUNK M2.1 – Backend classification.
FIRST check the current code (issues/models.py, serializers, filters, services, dashboard and reports code, core/tests.py and the issues tests) and tell me what uses priority values P0-P3 and the component field.

1) Priority P1-P4. Change the priority choices to P1, P2, P3, P4. Add a REVERSIBLE data migration that converts existing rows P0->P1, P1->P2, P2->P3, P3->P4 safely (a single UPDATE with CASE, or highest value first, so no row is converted twice) and a reverse that does the opposite. Show me the migration plan in the Plan step BEFORE writing it. Do not run migrate on my real database; I will run it after taking a backup. Test the forward and reverse migration inside the test suite on a temporary database.
Everything that used the old values must change: the serializer's priority_label becomes P1 Critical, P2 High, P3 Medium, P4 Low and add priority_meaning (P1 Fix immediately, P2 Fix soon, P3 Fix when possible, P4 Low priority); validation messages; filters; dashboard and report code; import_dataset (convert incoming P0-P3 CSV values to P1-P4 so a fresh import also ends up with P1-P4: P1 26, P2 142, P3 345, P4 237); Postman collection; and all existing tests (list every changed test in the phase notes). The issue type choices keep all five types including Support Ticket.
2) Affected module. Keep the database column "component". In the API expose "module" as a read/write alias of the same column (read returns both module and component; on write accept either, module wins). Required on create (400 if missing or blank), trimmed, max 100 characters; optional on PATCH. Add GET /api/issues/modules/?project=<project_id> returning the sorted distinct module names for that project (all projects if omitted), for any logged-in user (a developer only gets modules from issues they can see). Add a list filter ?module= (case-insensitive contains).
3) Also make sure environment (Development, QA, Staging, Production) and business_impact (Critical, High, Medium, Low) are validated choices on create and edit, and optional.
4) Tests (APITestCase): priority values accepted and invalid ones rejected (P0 and P5 -> 400), the data migration forward and reverse with exact counts on a small fixture, module required on create, module filter, modules endpoint (scoping for a developer), environment and business_impact validation, labels in the serializer, and every earlier test updated for P1-P4.
Run the full suite and show the real output.
```

**Checkpoint:**
1. Read the migration plan in Cline's plan. When you approve and Cline finishes, run `python manage.py test` (must end in `OK`).
2. Apply the migration on your real database (the backup exists):
```powershell
cd S:\bugflow\backend
.\venv\Scripts\Activate.ps1
python manage.py migrate
psql -U postgres -d bugflow_db -c "SELECT priority, COUNT(*) FROM issues_issue GROUP BY priority ORDER BY priority;"
```
Expected: **P1 26, P2 142, P3 345, P4 237** (if you have leftover test issues the numbers differ slightly).
3. With the server running and the helper functions loaded: `(Call GET '/issues/?priority=P1' $a.H).count` gives 26; `Call GET '/issues/modules/' $a.H` lists module names.

## Chunk M2.2 – Frontend: forms, list, badges, filters

**Goal:** the screens show and edit the new classification.

```
[standard first line]  Chunk number: M2.2

CHUNK M2.2 – Frontend classification (frontend only; do not change backend code).
FIRST read the real backend responses and the existing frontend (IssuesTable, Create/Edit forms, badges, filters, issueOptions.js) and tell me what you found.
1) Update issueOptions.js: types (Bug, Feature Request, Enhancement, Technical Debt, Support Ticket), severities (Critical, High, Medium, Low), priorities P1-P4 with meanings (P1 Fix immediately, P2 Fix soon, P3 Fix when possible, P4 Low priority) and labels (Critical, High, Medium, Low), environments (Development, QA, Staging, Production), business impacts.
2) Create and Edit Issue forms: add dropdowns for Issue Type, Severity, Priority (options shown as "P1 - Fix immediately" etc.), Environment, Business Impact, and an "Affected Module" field (ModuleCombobox: a text input with suggestions from GET /issues/modules/?project=<selected project>, reloaded when the project changes; the user may also type a new module). Module is required on create. Add an optional Steps to Reproduce textarea. Show field errors from the server.
3) Badges: PriorityBadge shows "P1" with color (P1 red, P2 orange, P3 yellow, P4 green) and a tooltip with the meaning; add SeverityBadge and TypeBadge with colors; keep StatusBadge. On the issue details page show "P1 - Fix immediately (Critical)".
4) Issues table: columns ID, Title, Type, Severity, Priority, Module, Status, Assigned To, Created, Actions. Add filters Severity and Module (a text box) next to Project, Type, Status, Priority; they live in the URL like the others; Clear resets all. Update the dashboards, reports and any other place that showed P0-P3 or the old labels.
5) Show Environment, Business Impact and Steps to Reproduce on the details page.
Do not build comments, attachments, sprints or workflow changes. Run npm run build and show the real output.
```

**Checkpoint (screenshot each):**

| Test | Expected |
|---|---|
| Create Issue as Tester | Dropdowns for Type, Severity, Priority, Environment, Business Impact; Module combobox shows suggestions for the chosen project; submitting without a module shows an error |
| Create a valid issue | Opens its details page showing "P1 - Fix immediately (Critical)" and the module |
| Issues list | Columns include Severity, Priority, Module with colored badges |
| Filters | Severity, Priority P1 (26 issues), Module text, combined; Clear works; URL keeps them |
| Edit an issue | The new fields are editable and saved |
| Old values | No "P0" anywhere in the UI, dashboards or reports |

Commit: `Day 1 (M2): classification, priority P1-P4, affected module`.

---

# DAY 2 – Collaboration: comments, attachments, activity history

## Chunk M2.3 – Backend: collaboration

**Goal:** comments, attachments and the activity history work through the API and every change is logged.
**Understand:** why history is written in the same transaction as the change (so the two can never disagree); why files are served through an endpoint (so permissions apply).

```
[standard first line]  Chunk number: M2.3

CHUNK M2.3 – Backend collaboration. Create the Django app "collaboration" following architecture.md sections 2-6 and prd.md section 5.
FIRST inspect issues/services.py, views, serializers and tests and tell me where create, edit (PATCH), assign and status change happen. Show the migration plan in the Plan step before writing migrations. Do not run migrate on my real database.

1) Models and migrations: Comment, Attachment, Activity exactly as in architecture.md 3.3-3.5. A data migration that backfills ONE CREATED activity per existing issue (actor = created_by, time = created_date at 00:00 UTC, message "Issue created by <name> (backfilled)"), idempotent. Set MEDIA_ROOT to backend/media (create it, make sure it is git-ignored) and do NOT add any public media URL route. Activity is read-only in the Django admin.
2) collaboration/services.py: log_activity(issue, actor, action, message, old=None, new=None) and validate_attachment(file) (extension whitelist png/jpg/jpeg/pdf/txt/log, max 5 MB, max 10 per issue, signature check: PNG 89 50 4E 47, JPEG FF D8 FF, PDF "%PDF-", txt/log: no NUL bytes and valid UTF-8; reject a renamed file whose content does not match; sanitize the original name: drop any path, control characters, limit to 150 characters; content type comes from a fixed whitelist, never from the client). Avoid circular imports (import inside functions if needed).
3) Hook logging into the EXISTING actions, inside the same transaction.atomic as the change: issue create (CREATED), PATCH (UPDATED: message lists changed fields, with old -> new for short fields and just "description edited" for long text; no entry when nothing changed), assign and unassign (ASSIGNED, UNASSIGNED with the person's name), status change (STATUS_CHANGED, old and new). Messages as in architecture.md section 8.
4) Endpoints (architecture.md section 5): comments (list oldest first paginated, add, edit own with is_edited, delete own or ADMIN/PM), attachments (list, multipart upload with optional description, download through the API with Content-Disposition attachment, X-Content-Type-Options nosniff and the whitelisted content type, delete by uploader/ADMIN/PM), activity (newest first, paginated). Every endpoint uses the same visibility scoping as issues (a DEVELOPER only for issues assigned to them, otherwise 404). Comment add/delete and attachment add/remove also write activity rows. Deleting an attachment or an issue removes the files from disk after the transaction commits; a failed upload leaves no file and no row. Comment body: required, 1-2000 characters after trim.
5) Tests (APITestCase, use a temporary media directory): every role on every endpoint (200/201/204/403/404), comment validation (empty, whitespace, 2001 chars), edit/delete rules, attachment validation (wrong extension, renamed fake file, oversize, 11th file, traversal-style name), download permission (developer on someone else's issue gets 404), download headers, file cleanup on delete, activity rows for every logged action in the right order with the right actor and message, activity cannot be edited or deleted through the API, backfill idempotent, and a rollback test (if the change fails, no activity row remains).
Run the full suite and show the real output.
```

**Checkpoint:**
```powershell
python manage.py test
python manage.py migrate
psql -U postgres -d bugflow_db -c "SELECT action, COUNT(*) FROM collaboration_activity GROUP BY action;"
```
Expected: tests `OK`; `CREATED` = **750** (backfill). Then in PowerShell: add a comment as the Tester and read the activity list:
```powershell
Call POST "/issues/BUG-00001/comments/" $t.H @{body='First comment from the tester'}
(Call GET "/issues/BUG-00001/activity/" $t.H).results | Select-Object -First 3
```

## Chunk M2.4 – Frontend: issue details tabs

```
[standard first line]  Chunk number: M2.4

CHUNK M2.4 – Frontend collaboration (frontend only; do not change backend code).
FIRST read the real collaboration endpoints and the existing IssueDetails page and tell me what you found.
Rebuild the Issue Details page with tabs: Details, Comments (n), Attachments (n), Activity History (replace the old "coming later" placeholders; do NOT build a Related Issues tab). Keep all existing actions (status update, assign, edit, delete) working.
- Comments tab: list oldest first with initials avatar, author name and role badge, timestamp (local time, full date and time on hover), "edited" marker; a textarea "Write a comment..." with a Post Comment button (disabled when empty, shows server errors); Edit and Delete in a small menu for the author, and Delete for ADMIN and PM. Plain text only; render with normal React text (never dangerouslySetInnerHTML); keep line breaks.
- Attachments tab: list with an icon by type, file name, size (KB/MB), uploader, date, description; Download button (fetch through the API client as a blob and save with the file name); Upload File button with an optional description, client-side checks (type png/jpg/jpeg/pdf/txt/log, max 5 MB, max 10) and the server's error text; Delete for uploader, ADMIN, PM with a confirmation.
- Activity History tab: timeline (dot, message, actor, timestamp) newest first with "Load more" for pagination.
- Tab labels show counts; after posting or uploading, refresh the lists and counts; loading, error and empty states everywhere; role-based buttons only as convenience.
Run npm run build and show the real output.
```

**Checkpoint (screenshot each):**

| Test | Expected |
|---|---|
| Tester posts a comment on an issue | Appears with name, role, time; the tab count goes up |
| Developer (assigned) comments | Works; on an issue not assigned to them the page shows "not found" |
| Edit own comment | Shows "edited"; another user has no Edit button |
| `<script>alert(1)</script>` as a comment | Displayed as plain text, no popup |
| Upload a small `.png` or `.txt` | Listed with size and uploader; Download gives the same file |
| Upload a `.exe` renamed to `.png`, and a file over 5 MB | Rejected with a clear message |
| Activity History | Shows "Issue created", plus every comment, upload, assignment and status change you made, newest first |
| Delete an attachment | Removed; check that the file is gone from `backend\media` |

Commit: `Day 2 (M2): comments, attachments, activity history`.

---

# DAY 3 – Sprint planning and backlog

## Chunk M2.5 – Backend: sprints

**Goal:** a Sprint table, the 48 sprints loaded, issues linked by a real foreign key, and the backlog and board APIs.
**Understand:** why the order matters (create the table, load sprints, THEN turn the text column into a foreign key).

```
[standard first line]  Chunk number: M2.5

CHUNK M2.5 – Backend sprints. Create the Django app "sprints" following architecture.md sections 3.1-3.2, 4 and 5 and prd.md section 6.
FIRST inspect issues/models.py (sprint_id is currently a plain text column), core import_dataset and the tests, and tell me what you found. Show the migration plan in the Plan step BEFORE writing migrations. Do not run migrate on my real database.

1) Sprint model as in architecture.md 3.2 (text primary key sprint_id, project FK, sprint_name unique per project, goal, start_date, end_date, status PLANNED/ACTIVE/COMPLETED, created_by, created_at). Validate end_date >= start_date. Server-generated id for new sprints: SP-<project number 2 digits>-<next sequence 2 digits> (PRJ-003 with highest sequence 6 gives SP-03-07).
2) Migrations in this order: (a) create the Sprint table; (b) a data step that loads the 48 rows from backend/data/sprints.csv (utf-8-sig, idempotent: skip rows that already exist; clear error if the file is missing while issues reference sprints; statuses are uppercase COMPLETED); (c) alter issues.sprint_id from text to a ForeignKey named "sprint" (null=True, on_delete=SET_NULL, SAME database column sprint_id, no data loss). Test the whole sequence on a temporary database, including a fresh database with no issues.
3) import_dataset also loads sprints.csv (before issues), idempotent; update its tests: 48 sprints, 532 issues with a sprint, all issue sprints belong to the issue's project.
4) sprints/services.py and endpoints per architecture.md section 5: sprint list (filters project and status, paginated), create (ADMIN any project, PM only projects they manage; one PLANNED sprint name unique per project), detail with summary {total, completed (Resolved+Closed), in_progress (In Progress+Testing), remaining (Open)}, edit (not COMPLETED), delete (PLANNED and empty only), start (only one ACTIVE per project) and complete (unfinished issues, meaning not Resolved/Closed, return to the backlog automatically; Done issues stay), board endpoint returning columns todo / in_progress / done from ONE server-side mapping (To Do: Open; In Progress: In Progress and Testing; Done: Resolved and Closed) with cards {issue_id, title, issue_type, severity, priority, priority_label, status, assigned_to_name, module, updated_date}, assign-issues and remove-issues (bulk, issue must be in the same project, sprint not COMPLETED, issue not Resolved/Closed on assign), and GET /api/backlog/?project=&search= (no sprint and status Open/In Progress/Testing; ADMIN all, PM managed projects; others 403).
Visibility scoping: a DEVELOPER's board and sprint views only show issues assigned to them. COMPLETED sprints are read-only.
5) Activity logging (same transaction): SPRINT_ADDED, SPRINT_REMOVED (including "Removed from sprint X (sprint completed)") using collaboration.log_activity.
6) Add the issue serializer fields sprint (id) and sprint_name, and an issues filter ?sprint=.
7) Tests: model validation, id generation, create/edit/start/complete/delete rules and roles (PM limited to managed projects), single ACTIVE sprint, assign and remove (cross-project 400, completed sprint 400, resolved issue 400), complete-sprint automation, backlog definition and scoping, board mapping and summary numbers, developer scoping, activity rows, migration forward and fresh.
Run the full suite and show the real output.
```

**Checkpoint:**
```powershell
python manage.py test
python manage.py migrate
psql -U postgres -d bugflow_db -c "SELECT COUNT(*) FROM sprints_sprint;"
psql -U postgres -d bugflow_db -c "SELECT COUNT(*) FROM issues_issue WHERE sprint_id IS NOT NULL;"
psql -U postgres -d bugflow_db -c "SELECT status, COUNT(*) FROM sprints_sprint GROUP BY status;"
```
Expected: tests `OK`; **48** sprints; **532** issues with a sprint; `COMPLETED` 48. Then `(Call GET '/backlog/' $a.H).count` should show **87** (Admin, all projects).

## Chunk M2.6 – Frontend: sprints, backlog, board

```
[standard first line]  Chunk number: M2.6

CHUNK M2.6 – Frontend sprints (frontend only; do not change backend code).
FIRST read the real sprint, board and backlog endpoints and the existing layout/menus and tell me what you found.
1) Menus: ADMIN adds Sprints and Backlog; PROJECT_MANAGER replaces the placeholder Sprints and adds Backlog; DEVELOPER and TESTER get Sprints (read-only). Remove the old placeholder "Comments" menu item for DEVELOPER (comments live on issues). Settings stays a placeholder. Keep exactly one active highlight.
2) /sprints: project filter and status filter, list of sprints (name, project, dates, status badge, issue counts), a "+ Create Sprint" button for ADMIN and PM (modal: project [PM sees only managed projects], name, goal, start date, end date; show server errors).
3) /sprints/:id: header with name, status badge, dates, goal; summary cards (Total, Completed, In Progress, Remaining); buttons Start Sprint and Complete Sprint (ADMIN and PM; confirm before complete and say how many unfinished issues will return to the backlog); Edit for non-COMPLETED. Tabs: Sprint Board and Sprint Details. Sprint Board shows the three server-provided columns To Do (n), In Progress (n), Done (n) with cards (ID, title, type/severity/priority badges, assignee, date). Each card has a small status control that offers the next status for that user and updates through the existing status endpoint, then refreshes the board and the summary. For a COMPLETED sprint hide the controls (read-only). ADMIN and PM also get a left Backlog panel for that sprint's project with search and "Add to Sprint" buttons, and a "Remove from sprint" action on cards of a non-COMPLETED sprint.
4) /backlog (ADMIN, PM): choose a project (PM sees only managed projects), search box, a table of backlog issues with checkboxes (ID, Title, Type, Severity, Priority, Module, Status), a sprint selector (PLANNED and ACTIVE sprints of that project) and an "Assign to Sprint" button for the selected issues; show how many were added; show server errors.
5) Route guards: /backlog ADMIN and PM; sprint management buttons only for ADMIN and PM; others read-only. Loading, error and empty states everywhere.
Do not build drag-and-drop or charts. Run npm run build and show the real output.
```

**Checkpoint (screenshot each):**

| Test | Expected |
|---|---|
| Admin: Sprints | 48 existing COMPLETED sprints; filter by project and status works |
| Open a COMPLETED sprint | Board is read-only, with counts and cards |
| Create a sprint for a project (PM only sees managed projects) | New PLANNED sprint |
| Backlog (87 issues for Admin) | Search, tick 3 issues, assign to the new sprint; the backlog count drops by 3 |
| Cross-project attempt | Cannot happen from the UI; the API returns 400 if forced |
| Start the sprint, then change card statuses | Cards move between columns; summary numbers update |
| Complete the sprint | Unfinished issues return to the backlog |
| Developer opens Sprints | Sees only own issues; no create or assign buttons |

Commit: `Day 3 (M2): sprints, backlog, board`.

---

# DAY 4 – Workflow automation and lifecycle validation

## Chunk M2.7 – Backend: forward-only workflow and automation

```
[standard first line]  Chunk number: M2.7

CHUNK M2.7 – Backend workflow. Follow prd.md section 7 and architecture.md sections 4-5 exactly.
FIRST read issues/services.py (can_change_status), the status view, the activity logging and ALL tests that use status transitions (including Milestone 1 tests), and tell me which tests will change.
1) Make the workflow strictly forward-only: Open -> In Progress, In Progress -> Testing, Testing -> Resolved, Resolved -> Closed. REMOVE Testing -> In Progress everywhere (service, tests, test-cases docs, Postman). Role rules: DEVELOPER (own assigned issues) the first two; TESTER only Testing -> Resolved; ADMIN and PM any allowed transition. Check order: unknown status 400, invalid transition 400, role not allowed 403.
2) Messages (wording as in prd.md FR-4.1): invalid transition: "Invalid transition: you cannot move an issue from Testing to In Progress. Next allowed status: Resolved." (for Closed say there is no next status); role: "Your role (DEVELOPER) cannot move an issue from Testing to Resolved." Provide the same text in a field "detail".
3) Add GET /api/issues/{id}/transitions/ returning {"current": "...", "allowed": [...]} for the current user (role-aware, empty when none), visible only to users who can see the issue.
4) Put status change in change_status(user, issue, new_status) inside transaction.atomic: validate, update status, automation (when Resolved: resolved_date = today and resolution_time_hours = (resolved_date - created_date).days * 24, documented as day-level precision), log STATUS_CHANGED (actor, old, new). Closed does not change those fields. Also verify complete_sprint automation from M2.5 still works and is logged.
5) Update every affected existing test with the reason noted, and add tests: every allowed and every forbidden transition per role (full matrix), message texts, 400 vs 403 order, transitions endpoint per role and status, automation values, activity row for each change with actor and timestamp, rollback on failure.
Run the full suite and show the real output. List every test you changed.
```

**Checkpoint:** `python manage.py test` must end in `OK`. Then, with the helpers loaded, this script shows the rules live (creates one issue and deletes it at the end):
```powershell
$projId = (Call GET '/projects/' $t.H).results[0].project_id
$new = Call POST '/issues/' $t.H @{title='Workflow demo issue'; description='Testing the lifecycle'; issue_type='Bug'; severity='High'; priority='P1'; project=$projId; module='Login'}
$id = $new.issue_id; "Created $id"
Call POST "/issues/$id/assign/" $pm.H @{assigned_to=$dev.U.user_id}
"--- invalid: Open -> Testing (expect HTTP 400 with the message) ---"; Call POST "/issues/$id/status/" $dev.H @{status='Testing'}
Call POST "/issues/$id/status/" $dev.H @{status='In Progress'}
Call POST "/issues/$id/status/" $dev.H @{status='Testing'}
"--- Tester: back to In Progress (expect HTTP 400) ---"; Call POST "/issues/$id/status/" $t.H @{status='In Progress'}
"--- Developer: Testing -> Resolved (expect HTTP 403) ---"; Call POST "/issues/$id/status/" $dev.H @{status='Resolved'}
Call POST "/issues/$id/status/" $t.H @{status='Resolved'} | Select-Object issue_id, status, resolved_date, resolution_time_hours
Call POST "/issues/$id/status/" $pm.H @{status='Closed'}
(Call GET "/issues/$id/activity/" $a.H).results | Select-Object -ExpandProperty message
Call DELETE "/issues/$id/" $pm.H
```
The activity list should show the whole story in order, and the two rejected moves must not appear in it.

## Chunk M2.8 – Frontend: status panel and stepper

```
[standard first line]  Chunk number: M2.8

CHUNK M2.8 – Frontend workflow (frontend only; do not change backend code).
FIRST read the real transitions and status endpoints, the existing status control (utils/statusRules.js), the sprint board cards and the details page, and tell me what you found.
1) Replace the duplicated client-side rules: delete utils/statusRules.js and use GET /issues/{id}/transitions/ everywhere (details page and board cards).
2) Issue details: add a StatusStepper (Open - In Progress - Testing - Resolved - Closed) that highlights the current status and marks earlier ones as done. Add a StatusPanel: current status, a dropdown listing ALL OTHER statuses with the allowed ones first and the others labeled "- not allowed", an "Update Status" button, and an info box "Allowed transition: <current> -> <next>" (or "No further transitions for your role" when none). Selecting a not-allowed status is allowed in the UI on purpose: the button still sends the request, and the server's rejection message is shown in a red "Invalid Transition" box; on success show a green "Status updated successfully!" box, then refresh the stepper, the activity history and counts. Never fake a result: show exactly what the server returned.
3) Board cards keep a compact control that offers only the allowed next statuses from the transitions endpoint.
4) Remove any leftover code or tests referring to the old Testing -> In Progress step.
Run npm run build and show the real output.
```

**Checkpoint (screenshot each):**

| Test | Expected |
|---|---|
| Developer on an Open issue, choose Testing | Red "Invalid Transition" box with the server's message; status unchanged |
| Developer chooses In Progress, then Testing | Green success box each time; stepper moves; Activity History shows both |
| Tester on a Testing issue, choose In Progress | Red box (not allowed) |
| Tester chooses Resolved | Success; resolved date shown |
| PM chooses Closed | Success; stepper complete; no further transitions |
| Board card status control | Offers only the allowed next status; the board and summary update |

## Optional chunk M2.9 – Dashboard extras (only if time remains)

Add a Sprint Overview card and a Recent Activity list to the dashboards (from existing endpoints; add `GET /api/activity/recent/` if needed, scoped like issues). Not required by the mentor's written scope.

Commit: `Day 4 (M2): forward-only workflow, transitions, automation, status panel`.

---

# DAY 5 – Integration, testing and demo

## Chunk M2.10 – Coverage audit and regression

```
[standard first line]  Chunk number: M2.10

CHUNK M2.10 – Test coverage audit (no application code changes unless I approve).
1) Read every case in docs/milestone2/test-cases.md and the Milestone 1 docs/test-cases.md. For each case ID find the backend test that covers it: COVERED (name the test), PARTIAL (what is missing) or MANUAL (needs a browser or real database).
2) Write the missing automatable tests (APITestCase). If a new test fails because of a real bug, STOP and tell me the case ID, the failure and the likely cause BEFORE fixing anything.
3) Create docs/milestone2/test-results.md: the real output of python manage.py test (count, OK or failures) and a table Case ID | Description | Coverage | Result (Pass only if an automated test actually passed; otherwise "To do manually"). List the MANUAL cases grouped by area.
Also run a Milestone 1 regression summary: confirm which M1 tests were changed in Milestone 2 and why.
Show the real test output.
```

Then you run the MANUAL cases from `test-cases.md` in the browser (fill in Actual and Status), and send me any failure.

## Chunk M2.11 – Documentation

```
[standard first line]  Chunk number: M2.11

CHUNK M2.11 – Documentation. Do not change application code. Inspect the real repo first and document only what exists.
Update README.md with the Milestone 2 features (classification, comments and attachments, activity history, sprints and backlog, validated workflow and automation), setup changes (migrations order, the backend/media folder, importing sprints, the backup note), the new API endpoint table, the permission summary additions, and "Known limitations and deviations" (strict forward-only workflow per the mentor's document, P1-P4 conversion from the dataset's P0-P3, day-level resolution time, plain-text comments, no drag-and-drop, local file storage, synthetic data). Create docs/milestone2/milestone2-summary.md (one page) with a table of the mentor's Milestone 2 deliverables and testing deliverables, each with status and where the evidence is. Mark anything not fully done honestly. Check .gitignore covers .env, venv, node_modules, dist, __pycache__, backend/media and backup/.
```

## Demo script (about 10 minutes; practise twice)

**Setup:** PostgreSQL running, backend and frontend started, one browser window per role already logged in (Admin, PM, Developer, Tester), pgAdmin open on `issues_issue`.

1. **Tester** creates a new issue with Type, Severity, Priority P1, Environment and Affected Module. "Classification and prioritization are validated and stored."
2. **Tester** posts a comment and uploads a screenshot. "Plain-text comments with author and time; files are checked and downloaded only through the API."
3. **PM** opens the Backlog, finds the issue, assigns it to a Developer, and adds it to a **new sprint** (create it first, start it). "Sprints belong to a project; only the sprint's project issues can join."
4. **Developer** opens the sprint board, tries **Open → Testing** on the issue (red "Invalid Transition" box), then moves it In Progress and Testing, and comments "Fixed, please verify."
5. **Tester** moves it to Resolved (resolved date and hours set automatically). **PM** closes it.
6. Show **Activity History** with every step, the sprint **board** with the card in Done, and the summary counts.
7. Show a rejected action: Tester tries Testing → In Progress (rejected) and the Developer's forbidden pages.
8. **pgAdmin:** the issue row, the comment, the attachment record and the activity rows.
9. Show `docs/milestone2/test-results.md` (all tests pass) and the regression point: "Milestone 1 features still work; I only changed tests where the mentor's rules changed."

## Final commit and merge

```powershell
cd S:\bugflow
git status
git add .
git commit -m "Day 5 (M2): integration, testing, documentation"
git push -u origin milestone-2
git tag -a milestone-2 -m "BugFlow Milestone 2 complete"
git push --tags
```
Check that no `.env`, `backup/` or `backend/media/` files appear in `git status`. After the evaluation, merge `milestone-2` into `main` if you want a single branch.
