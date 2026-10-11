# BugFlow – Milestone 1 Build Phases

> Build **one phase at a time**. After each phase: run the checkpoint, read the explanation, confirm, then move on.
> Each phase has: goal, what to understand, an **Antigravity prompt** (copy-paste), commands, and a **checkpoint** (how you know it works).
> Put all `.md` files in the repo under `docs/`. Commands below are for Windows PowerShell; on Mac/Linux, activate the venv with `source venv/bin/activate`.

**Daily evidence (do this every day):** 1) commit and push to GitHub, 2) take screenshots of what works, 3) add a short entry to `docs/daily-progress.md`.

**Standard first line of every Antigravity prompt:**
```
Read docs/prd.md, docs/architecture.md and docs/rules.md first. Follow them strictly. Work only on the phase below, then stop and give me the report described in rules.md section 3.
```

---

## Phase 0 – Prerequisites (before Day 1, ~1 hour)

**Goal:** a working machine and an empty repo.

Install: Python 3.11+, Node.js 20+, PostgreSQL (note the `postgres` password you set), pgAdmin (optional but great for screenshots), Git, Postman.

```powershell
python --version
node --version
psql --version
git --version
```

Create the repo and folders:
```powershell
mkdir bugflow; cd bugflow
git init
mkdir backend, frontend, docs
```
Copy `prd.md`, `architecture.md`, `rules.md`, `phases.md` into `docs/`. Copy the 4 CSV files (`users.csv`, `projects.csv`, `workflow_states.csv`, `issues.csv`) into `backend/data/` (create that folder). Keep `sprints.csv`, `resolution_suggestions.csv` and the ML script somewhere safe for later.

**Checkpoint:** all four version commands print a version; the `docs/` folder holds the md files.

---

# DAY 1 – Project Setup & Database

## Phase 1.1 – Backend skeleton

**Goal:** a running Django project with the right apps and settings.
**Understand:** Django *project* (`config`) vs *apps* (`accounts`, `projects`, `issues`, `core`); why secrets go in `.env`.

```
[standard first line]

PHASE 1.1 – Backend skeleton.
In backend/: create a venv, install django, djangorestframework, djangorestframework-simplejwt, django-filter, django-cors-headers, psycopg[binary], django-environ and write requirements.txt.
Create Django project "config" and apps accounts, projects, issues, core.
Configure settings to read from .env via django-environ: DJANGO_SECRET_KEY, DJANGO_DEBUG, DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, JWT_ACCESS_MINUTES, JWT_REFRESH_DAYS, DEMO_PASSWORD, CORS_ALLOWED_ORIGINS. Use PostgreSQL as the database. Create .env.example (fake values) and a root .gitignore per rules.md.
Add DRF defaults: IsAuthenticated by default, pagination size 20, django-filter + SearchFilter. Do NOT write models yet.
Add a public GET /api/health/ returning {"status":"ok","database":"connected"} (run a trivial DB query).
```

**Checkpoint:**
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py check
```
Expected: "System check identified no issues". (The database must exist first; see 1.2.)

## Phase 1.2 – PostgreSQL + models

**Goal:** the `bugflow_db` database and the four tables.
**Understand:** a *model* = a Python class that becomes a table; a *migration* creates it; a *foreign key* links tables.

Create the database:
```powershell
psql -U postgres -c "CREATE DATABASE bugflow_db;"
```
Put the real DB password in your local `.env` (never commit it).

```
[standard first line]

PHASE 1.2 – Models and migrations.
Following architecture.md section 4 exactly:
- accounts.User: custom user model (AbstractBaseUser + PermissionsMixin), primary key user_id (CharField), login by email (USERNAME_FIELD = "email"), fields display_name, email (unique), role (ADMIN/PROJECT_MANAGER/DEVELOPER/TESTER), is_active. Set AUTH_USER_MODEL BEFORE the first migration. Add a UserManager with create_user and create_superuser.
- projects.Project, issues.WorkflowState, issues.Issue with all fields, choices, FKs, indexes and on_delete rules from architecture.md.
Register all models in Django admin. Run makemigrations and migrate. Add a short comment on each model explaining what it stores.
```

**Checkpoint:**
```powershell
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open http://localhost:8000/api/health/ (expect `{"status":"ok","database":"connected"}`) and http://localhost:8000/admin/ (log in; you see the four tables). In pgAdmin, confirm the tables exist under `bugflow_db`.

## Phase 1.3 – Dataset import

**Goal:** load users, projects, workflow states and 750 issues into PostgreSQL.
**Understand:** the import order (parents first) and what *idempotent* means (safe to run twice).

```
[standard first line]

PHASE 1.3 – Dataset import.
Create the management command "import_dataset" (python manage.py import_dataset) following architecture.md section 7: read backend/data/*.csv with utf-8-sig, order workflow_states -> users -> projects -> issues, idempotent via update_or_create on the text primary key, blank -> NULL, correct types, set all user passwords to DEMO_PASSWORD from .env using set_password. Do not import sprints or resolution suggestions; store sprint_id as plain text.
At the end print: row counts per table, issue counts per status, and one sample login (email) for each role.
Write tests: command runs twice with the same counts (20/8/5/750), status counts match (Open 114, In Progress 135, Testing 66, Resolved 134, Closed 301), all issue foreign keys resolve, duplicate_of links valid.
```

**Checkpoint:**
```powershell
python manage.py import_dataset
python manage.py import_dataset
python manage.py test
```
Expected: counts 20 / 8 / 5 / 750 both times; status counts as in the rules; tests pass. Screenshot: terminal output and pgAdmin showing the `issues` table.

**Day 1 evidence:** terminal import output, pgAdmin tables, Django admin issue list, `/api/health/` JSON. Commit: `Day 1: setup, PostgreSQL, models, dataset import`.

---

# DAY 2 – Login & Role Management

## Phase 2.1 – Auth API

**Goal:** register, login (JWT with role), refresh, `me`.
**Understand:** authentication vs authorization; what a JWT contains; why passwords are hashed.

```
[standard first line]

PHASE 2.1 – Authentication API.
Implement with SimpleJWT, per architecture.md section 5:
- POST /api/auth/login/ {email,password} -> {access, refresh, user{user_id, display_name, email, role}}; add the role claim to the token.
- POST /api/auth/register/ {display_name, email, password, confirm_password} -> creates a TESTER (ignore any role sent by the client); generate the next user_id (USR-xxx); validate unique email and password strength.
- POST /api/auth/refresh/ and GET /api/auth/me/.
Passwords are hashed. Return clear errors (401 wrong credentials, 400 validation).
Write tests: register, duplicate email, client cannot choose role, login success, wrong password 401, /me with and without a token.
```

**Checkpoint:** `python manage.py test` passes. In Postman: register a new user, log in with an imported demo account (email from the import output, password = your `DEMO_PASSWORD`), call `/api/auth/me/` with `Authorization: Bearer <access>`. Wrong password returns 401.

## Phase 2.2 – Roles, permissions, user management

**Goal:** the server enforces the permission matrix.
**Understand:** a *permission class* is a gate that runs before the view.

```
[standard first line]

PHASE 2.2 – Role permissions and user management.
Create core/permissions.py with IsAdmin, IsAdminOrPM, IsDeveloper, IsTester and helper checks used later by issue endpoints (see the matrix in prd.md section 5).
Add the Admin-only users API: GET/POST /api/users/, GET/PATCH/DELETE /api/users/{id}/ (deactivate rather than hard-delete if the user has issues), and GET /api/users/?role=DEVELOPER for ADMIN and PM (dropdown for assignment). Only ADMIN can change a role.
Make sure every endpoint except register, login, refresh and health requires authentication.
Write tests: each role calling each users endpoint (200 or 403), no token -> 401.
```

**Checkpoint:** tests pass. Postman: Developer token calling `GET /api/users/` returns **403**; Admin token returns 200.

## Phase 2.3 – Frontend scaffold + login/register

**Goal:** a React app where you can register and log in, then land on a role placeholder.
**Understand:** the API client attaches the JWT; a protected route checks login and role.

```powershell
cd ..\frontend
npm create vite@latest . -- --template react
npm install axios react-router-dom recharts
```

```
[standard first line]

PHASE 2.3 – Frontend auth.
In frontend/ (Vite + React): create src/api (axios client reading the base URL from VITE_API_URL=http://localhost:8000/api, attaches the JWT, on 401 tries refresh then goes to login), src/auth (AuthContext, ProtectedRoute with role check), and pages: Login, Register, LoginSuccess ("Login Successful", Role, "Token: Generated (JWT)" text only, "Go to Dashboard" button), and a simple Dashboard placeholder showing the role.
Match the layout in prd.md section 12 (login with left dark panel, register with Full Name/Email/Password/Confirm Password). Handle loading and error states; show server error messages. Logout clears the session.
```

**Checkpoint:**
```powershell
npm run dev
```
Open http://localhost:5173: register a new account (becomes Tester), log in with each of the 4 demo roles, wrong password shows an error, logging out returns to login. Screenshot each role's placeholder dashboard.

**Day 2 evidence:** register page, login page, "Login Successful" screen, Postman 403 for a Developer. Commit: `Day 2: JWT auth, roles, frontend login`.

---

# DAY 3 – Issue Management

## Phase 3.1 – Issue CRUD API

**Goal:** create, list, view, edit, delete issues with role scoping.
**Understand:** serializers validate input; querysets decide what each role can see.

```
[standard first line]

PHASE 3.1 – Issue CRUD API.
Implement /api/issues/ (list, create), /api/issues/{id}/ (retrieve, PATCH, delete) per architecture.md section 6 and the matrix in prd.md section 5:
- Create: ADMIN, PM, TESTER. Required fields: title, description, issue_type, severity, priority, project. Status starts Open. created_by = logged-in user. Server generates the next issue_id (BUG-xxxxx) safely.
- List/retrieve: ADMIN, PM, TESTER see all; DEVELOPER only issues assigned to them.
- PATCH: ADMIN, PM, and a TESTER only on issues they created. Do not allow changing status or assigned_to through PATCH (separate endpoints next phase).
- DELETE: ADMIN, PM.
Add /api/projects/ (read for all, write for ADMIN/PM) and /api/workflow-states/.
Write tests for every role on every action (201/200/403/404), required-field errors, ID generation, developer scoping.
```

**Checkpoint:** tests pass; Postman collection can create an issue as Tester, edit it, delete it as PM; Developer cannot create (403).

## Phase 3.2 – Assignment and status workflow

**Goal:** assign developers and move issues through the lifecycle.
**Understand:** why one function decides every status change (`can_change_status`).

```
[standard first line]

PHASE 3.2 – Assignment and status.
- POST /api/issues/{id}/assign/ {assigned_to}: ADMIN, PM only; the target must be an active DEVELOPER; allow reassignment and unassignment (null).
- POST /api/issues/{id}/status/ {status}: implement one function can_change_status(user, issue, new_status) enforcing the allowed transitions and role rules from prd.md (Open->In Progress->Testing->Resolved->Closed, plus Testing->In Progress). DEVELOPER only on their own assigned issues (Open->In Progress, In Progress->Testing); TESTER only Testing->Resolved or Testing->In Progress; ADMIN/PM any allowed transition incl. Resolved->Closed. Invalid transition -> 400 with a clear message; role not allowed -> 403. Set resolved_date when status becomes Resolved.
Write tests for every allowed and forbidden transition per role.
```

**Checkpoint:** tests pass. Postman walkthrough: Tester creates → PM assigns → Developer In Progress → Testing → Tester Resolved → PM Closed. Jumping Open → Resolved returns 400. Export the Postman collection into `docs/`.

## Phase 3.3 – Issue screens

**Goal:** the Day 3 screens working against the API.

```
[standard first line]

PHASE 3.3 – Issue screens (frontend).
Build, using the real API and the layout in prd.md section 12: Issues list (table with ID, Title, Project, Type, Priority, Severity, Status, Assigned To, Actions), Create Issue form, Edit Issue form (Issue ID read-only), Issue Details page (status dropdown + Update Status button, tabs Description/Comments/History where Comments and History show "Coming in a later milestone"), Assign modal (Assign To list = developers), Delete confirmation modal. Show or hide buttons by role, but the API remains the real security. Priority badges show label + code, e.g. "High (P1)". Handle API errors (403/400) with readable messages. Add the sidebar and top bar layout used by all pages.
```

**Checkpoint:** in the browser, as Admin/PM/Tester/Developer, perform the actions each role is allowed to do; forbidden ones are hidden and, if forced, show an error. Screenshot: create form, list, edit, assign modal, status update, delete modal.

**Day 3 evidence:** screenshots above + Postman collection. Commit: `Day 3: issue CRUD, assignment, status workflow`.

---

# DAY 4 – Dashboard & UI

## Phase 4.1 – Dashboard + reports API

```
[standard first line]

PHASE 4.1 – Dashboard and reports API.
Implement GET /api/dashboard/summary/ returning the role-specific shapes in architecture.md section 6 (ADMIN, PROJECT_MANAGER, DEVELOPER, TESTER) with counts scoped as in prd.md section 7. Use aggregated database queries (no Python loops over 750 rows).
Implement GET /api/reports/issue-summary/ (by_type, by_status, rows, optional ?project=) and GET /api/reports/issue-summary/export/ (CSV) for ADMIN and PM. Implement GET /api/system/status/ for ADMIN (DB type, name, username, host, port, application status and port 8000; never the password).
Add issue-list filters and search: ?search= (title or issue_id), project, issue_type, status, priority, severity, assigned_to, created_by; ordering by created_date/priority.
Write tests: each role's dashboard numbers match the database (ADMIN: total 750 and the status counts), report totals, 403 for wrong roles, filter combinations.
```

**Checkpoint:** tests pass. Admin dashboard JSON shows `total_issues` 750 and `by_status` 114 / 135 / 66 / 134 / 301.

## Phase 4.2 – Dashboards, navigation, role menus

```
[standard first line]

PHASE 4.2 – Dashboards and navigation (frontend).
Build the role-specific dashboards from prd.md section 7 (cards, donut chart with recharts, Recent Issues, Recent Users, Project Overview, My Assigned Issues, Recent Reported Issues) and the sidebar menus per role, including: My Issues, Reported Issues, My Tests pages (reusing the issues table with the right filter) and a "Coming in a later milestone" page for Sprints, Comments, Settings. Top bar: bell icon (decorative), user menu with Logout. Guard all routes by role.
```

**Checkpoint:** each of the 4 roles sees its own dashboard and menu; numbers equal the database; Admin shows 750 total. Screenshot all four.

## Phase 4.3 – Search, filter, pagination UI

```
[standard first line]

PHASE 4.3 – Search, filter and pagination (frontend).
On the Issues page add: search box ("Search by title or ID"), filters (Project, Type, Status, Priority), a Clear link, server-side pagination with "Showing x–y of N issues" and page numbers. Keep filters in the URL query string so a refresh keeps them. My Issues page has tabs All/Open/In Progress/Resolved and a search box.
```

**Checkpoint:** search "payment", filter Status = Open + Priority = P0, change page; counts look right. Screenshot the filtered list.

## Phase 4.4 – Reports page + Database page

```
[standard first line]

PHASE 4.4 – Reports and Database pages (frontend).
Reports (ADMIN, PM): Issue Summary Report with "Issues by Type" donut, "Issues by Status" bar chart, details table, project filter, and an Export CSV button calling the export endpoint. (PDF export is an optional stretch; skip unless asked.)
Database (ADMIN only, read-only): tabs Users, Projects, Issues, Workflow States using paginated tables from the existing APIs, plus a connection card from /api/system/status/ (PostgreSQL, db name, username, host, port, "Django application is running on port 8000"). Never show a password or secret.
```

**Checkpoint:** Reports totals add up to the dashboard; CSV downloads and opens in Excel; Developer cannot open `/reports` or `/database`. Screenshot both pages.

**Day 4 evidence:** the four dashboards, filtered issue list, Reports, Database. Commit: `Day 4: dashboards, search/filter, reports, database page`.

---

# DAY 5 – Testing, Fixes & Demo

## Phase 5.1 – Run the full test plan

Use `docs/test-cases.md` (created next). Run all automated tests and the manual cases.

```
[standard first line]

PHASE 5.1 – Test and fix.
Run python manage.py test and report the exact output. Then I will give you failing manual cases from docs/test-cases.md one by one. For each: reproduce, write a failing test, fix the cause, show the passing test. Do not change expected results to make tests pass unless the docs are wrong, and tell me if so.
```

**Checkpoint:** all automated tests green; every case in `test-cases.md` marked Pass (or a documented known issue).

## Phase 5.2 – Verify data in PostgreSQL

In pgAdmin or psql, run:
```sql
SELECT status, COUNT(*) FROM issues_issue GROUP BY status ORDER BY status;
SELECT COUNT(*) FROM accounts_user;
SELECT COUNT(*) FROM projects_project;
```
Expected: statuses sum to your current issue total (750 plus any you created); users 20+ (plus registered accounts); projects 8. Create an issue in the UI, then confirm the new row exists in the table. (Table names may differ slightly; check pgAdmin.)

## Phase 5.3 – Documentation and demo

```
[standard first line]

PHASE 5.3 – Documentation.
Write README.md at the repo root: project overview, tech stack, setup instructions (Python venv, requirements, .env, create database, migrate, import_dataset, run backend, install and run frontend), demo accounts (emails from the import output; password from .env, do not print the real password in the README), feature list per day, how to run tests, known limitations and deviations from the PDF (see rules.md section 11), and a note that the dataset is synthetic. Create docs/milestone1-summary.md (one page) listing deliverables vs the PDF's Milestone 1 deliverables table. Do not claim anything that is not implemented.
```

**Demo script (practice twice, about 5 minutes):**
1. Show login; log in as Tester; create an issue.
2. Log in as PM; assign it to a Developer.
3. Log in as Developer; open My Issues; move it to In Progress, then Testing.
4. Log in as Tester; My Tests; mark Resolved.
5. Log in as PM; close it.
6. Log in as Admin; show the dashboard counts changed; search/filter; Reports; Database page.
7. Try a forbidden action as Developer to show 403/hidden menus.
8. Show the data in pgAdmin.

**Day 5 evidence:** test results, README, screenshots folder, recorded demo (optional). Commit: `Day 5: testing, fixes, documentation`.

---

## Deliverables checklist (from the PDF)

- [ ] Source code (backend + frontend)
- [ ] PostgreSQL database and schema
- [ ] UI screens: login, dashboard, create issue, issue list, edit issue
- [ ] APIs: authentication and issue management
- [ ] Test cases and results
- [ ] Documentation: overview, setup instructions, screenshots
- [ ] Working demo
