# BugFlow – Product Requirements (Milestone 1: Issue Tracking Foundation)

> Read this file first. It says WHAT we are building and WHY. `architecture.md` says HOW.
> Plain-language explanations are included on purpose: the owner (Swathi) must be able to explain every part in her mentor evaluation.

---

## 1. What BugFlow is

BugFlow is a **software issue tracking and resolution platform** (think of a small Jira).
Instead of tracking bugs in Excel or email, a team logs every issue in one system, assigns it, fixes it, tests it, and closes it.

The whole project is this journey:

**Report → Prioritize → Assign → Fix → Test → Close → Analyze**

Milestone 1 builds the first six words. "Analyze" (analytics, AI priority prediction, resolution suggestions) comes in later milestones.

## 2. Context

- This is an internship project, **Python full stack**. The project PDF mentions Java/Spring Boot, but the mentor instructed us to use **Python**. Python is the stack.
- Work is split into milestones. The mentor evaluates each milestone. Progress must be visible every day.
- The mentor asked us to **find our own dataset**. We use a synthetic BugFlow dataset (6 CSV files + data dictionary). It is **synthetic**: say so in docs and demo; never present it as real incident data.

## 3. Milestone 1 goal

A basic **working** version of BugFlow where:

1. Users can register and log in, and see only what their role allows.
2. Issues can be created, viewed, edited, deleted, assigned to a developer, and moved through statuses.
3. A dashboard shows issue counts and a searchable/filterable issue list.
4. All data lives in PostgreSQL (loaded from our dataset).
5. The whole thing is tested and can be demonstrated end to end.

## 4. Scope

### In scope (Milestone 1)
- Project setup, PostgreSQL connection, base structure
- Registration, login, JWT authentication, 4 roles, protected APIs
- Tables: users, projects, issues, workflow_states
- Issue CRUD, assignment, status updates
- Role-specific dashboards (summary cards, status chart, recent items), issue list with search/filter/pagination
- Role-based menus, a basic Reports page (Admin/PM), and a read-only Database page (Admin)
- Dataset import (users, projects, workflow_states, issues)
- Test cases + results, short documentation with screenshots, demo

### Out of scope (do NOT build now)
- Sprints and backlog (`sprints.csv` is kept for a later milestone)
- Comments, attachments, activity history
- Resolution suggestions / AI / priority prediction (`resolution_suggestions.csv` and the example ML script are for later)
- Analytics beyond the basic dashboard
- Git/CI integrations, Docker, GitHub Actions

## 5. Users and roles

| Role | Plain-language purpose |
|---|---|
| ADMIN | Runs the system: manages users and projects, can see everything |
| PROJECT_MANAGER | Organizes work: manages projects/issues, assigns issues, monitors progress |
| DEVELOPER | Fixes bugs: sees assigned issues, updates their status |
| TESTER | Finds and verifies bugs: reports issues, verifies fixes |

**Authentication** = "who are you?" (email + password). **Authorization** = "what are you allowed to do?" (your role).

### Permission matrix (proposed – owner may change)

| Action | ADMIN | PROJECT_MANAGER | DEVELOPER | TESTER |
|---|---|---|---|---|
| Manage users (create/edit/deactivate, change roles) | Yes | No | No | No |
| Create / edit projects | Yes | Yes | No | No |
| View projects | Yes | Yes | Yes | Yes |
| Create issues | Yes | Yes | No | Yes |
| View issues | All | All | Assigned to them only | All |
| Edit issue details | Yes | Yes | No | Own issues only |
| Delete issues | Yes | Yes | No | No |
| Assign / reassign issues | Yes | Yes | No | No |
| Change status | Any allowed transition | Any allowed transition | Own assigned issues: Open→In Progress, In Progress→Testing | Testing→Resolved, Testing→In Progress (fix rejected) |
| Close issues (Resolved→Closed) | Yes | Yes | No | No |
| View dashboard | Yes (all data) | Yes (projects they manage) | Yes (issues assigned to them) | Yes (issues they reported) |

Rules:
- Anything not allowed returns HTTP **403** with a clear message. A developer calling an admin-only API must get 403.
- **Self-registration always creates a TESTER** (lowest-risk role). Only an ADMIN can change a role. Never let a registering user pick their own role.

## 6. Issue model (what an issue is)

Issue types: Bug, Feature Request, Enhancement, Support Ticket, Technical Debt.
Severity: Critical, High, Medium, Low (technical/user impact).
Priority: **P0, P1, P2, P3** (urgency; P0 is most urgent). The UI may show a label (P0 = Critical, P1 = High, P2 = Medium, P3 = Low) but the stored value is P0–P3.
Business impact: Critical, High, Medium, Low.

**Status workflow** (ordered, from `workflow_states`): Open → In Progress → Testing → Resolved → Closed.
Resolved and Closed are terminal in this milestone.

Allowed transitions:
- Open → In Progress
- In Progress → Testing
- Testing → Resolved
- Testing → In Progress (fix rejected by tester)
- Resolved → Closed

Any other transition is rejected with HTTP 400 and a clear message. (The dataset has a `reopen_count` field; a reopen flow is a later milestone.)
Closed issues cannot be reassigned: the assign endpoint returns HTTP 400 with the message "Closed issues cannot be reassigned", and the UI hides the Assign button.

Fields required when creating an issue: title, description, issue_type, severity, priority, project.
Optional: assigned_to, component, environment, business_impact, steps_to_reproduce, expected_result, actual_result.
New issues start as **Open**. Issue IDs look like `BUG-00751` (next number after the highest existing).

## 7. Functional requirements

**FR-1 Setup (Day 1):** project runs, connects to PostgreSQL, tables exist, sample/dataset data is stored and verifiable.
**FR-2 Auth (Day 2):** register, login (email + password), JWT issued containing role, passwords stored hashed, protected APIs, 4 roles, role-based access enforced on the server (not only hidden in the UI).
**FR-3 Issue management (Day 3):** create, list, view, edit, delete, assign, update status — with the permission matrix above and the transition rules above.
**FR-4 Dashboard & UI (Day 4):** role-specific dashboards, status chart, recent issues, issue table (ID, title, type, priority, severity, status, assignee, actions), search by title or ID, filters (project, type, status, priority), pagination, role-based sidebar, navigation, basic Reports page, admin Database page. Follow the screen reference in section 12.
**FR-5 Database (Day 1–5):** schema matches `architecture.md`; dataset import is repeatable (running it twice does not duplicate rows).
**FR-6 Testing & demo (Day 5):** documented test cases with results, bugs found and fixed, screenshots, short documentation, demo of the full workflow.

### Dashboards (one per role – follow the PDF's sample screenshots)

Every role gets its own dashboard, scoped to the data that role may see:

| Role | Summary cards | Tables / charts |
|---|---|---|
| ADMIN | Total Users, Total Projects, then issue cards: Total, Open, In Progress, Testing, Resolved, Closed (all issues) | Status donut chart, Recent Issues (ID, Title, Type, Status, Priority), Recent Users (Name, Email, Role) |
| PROJECT_MANAGER | My Projects (projects they manage), then issue cards: Total, Open, In Progress, Testing, Resolved, Closed (issues in those projects) | Project Overview (Project Name, Total Issues, Open, In Progress) |
| DEVELOPER | Assigned Issues, In Progress, Resolved, Closed (issues assigned to them) | My Assigned Issues (ID, Title, Priority, Status) |
| TESTER | Reported Issues (created by them), Testing, Resolved, Closed (of those) | Recent Reported Issues (ID, Title, Severity, Status) |

The PDF requires "total, open, in-progress and resolved" counts; Testing and Closed cards are added so the numbers add up to Total.

### Role-based menus (from the PDF's Day 2 and Day 4 screenshots)
- ADMIN: Dashboard, Projects, Issues, Users, Reports, Database, Settings*, Logout
- PROJECT_MANAGER: Dashboard, Projects, Issues, Sprints*, Reports, Logout
- DEVELOPER: Dashboard, My Issues, Projects, Comments*, Logout
- TESTER: Dashboard, Report Issue, Reported Issues, My Tests, Issues, Logout

\* Placeholder page that says "Coming in a later milestone" (Sprints, Comments and Settings are out of scope).
**My Issues** = issues assigned to me. **Reported Issues** = issues I created. **My Tests** = issues currently in Testing status, waiting to be verified.

### Reports page (ADMIN, PROJECT_MANAGER)
The PDF's sample output shows a Reports page, so build a basic **Issue Summary Report**: "Issues by Type" donut chart, "Issues by Status" bar chart, and a details table (ID, Title, Type, Priority, Status, Assigned To, Created Date) with a project filter. **CSV export is required; PDF export is an optional stretch** if time remains.

### Database page (ADMIN only, read-only)
The PDF's Day 1 screenshots show a "Database Tables" view and a "PostgreSQL Connection" confirmation. Build a read-only page with tabs Users, Projects, Issues, Workflow States (paginated tables) and a connection card: database type PostgreSQL, database name, username, host, port, and application status "Django application is running on port 8000" (the PDF says Spring Boot on 8080; we use Django). **Never show the database password or any secret.** Add/edit/delete of users happens on the Users page, not here.

## 8. Dataset requirements

Source: the owner's synthetic BugFlow dataset. Facts the build must respect:
- `users.csv` 20 rows (1 admin, 3 PMs, 10 developers, 6 testers), **no passwords** → the import sets one demo password, stored hashed.
- `projects.csv` 8 rows. `workflow_states.csv` 5 rows. `issues.csv` 750 rows, 26 columns.
- IDs are text keys: `USR-001`, `PRJ-001`, `ST-01`, `BUG-00001` (all issue IDs start with `BUG-`, even for Feature Requests). Keep them as primary keys.
- Files are UTF-8 **with BOM**; dates are `YYYY-MM-DD`; blank cell = unknown/not applicable.
- 66 issues are unassigned (all Open); 218 have no sprint; 20 are duplicates (`duplicate_of_issue_id` points to an earlier issue).
- Data quirk: in most issues the description text names a different environment than the `environment` column. Treat the column as truth.
- `sprint_id` is stored as a plain optional text column now; the sprints table comes later.

## 9. Non-functional requirements

- Passwords are never stored or logged in plain text (Django's default password hashing is fine).
- Secrets (DB password, JWT secret) live in a `.env` file, never in code or Git.
- Every protected API checks authentication and role on the server.
- Clear JSON error messages with correct HTTP codes (400 validation, 401 not logged in, 403 not allowed, 404 not found).
- Lists are paginated (page size 20).
- Code is small, readable, and explainable by a student.

## 10. Acceptance criteria / demo flow

The mentor demo must work end to end:

1. Log in as each of the 4 roles; wrong password is rejected.
2. Admin sees Users/Projects/Issues; a Developer cannot reach admin features (403 / hidden menu).
3. Dashboard counts match the database (Total 750 after import: Open 114, In Progress 135, Testing 66, Resolved 134, Closed 301).
4. Tester creates an issue → PM assigns it to a Developer → Developer moves it to In Progress → Testing → Tester verifies → Resolved → PM closes → dashboard counts update.
5. Edit and delete an issue; invalid status jump is rejected.
6. Search by title/ID and filter by status/priority/project works.
7. Data is visible in PostgreSQL (psql or pgAdmin) to prove it is stored.

## 11. Glossary (easy words)

- **API:** a URL the frontend calls to get/save data (e.g., `GET /api/issues/`).
- **JWT:** a signed "ticket" the server gives after login; the frontend sends it with each request to prove who it is.
- **ORM:** lets us use Python classes instead of SQL to talk to the database.
- **Migration:** a versioned script that creates/changes database tables.
- **CRUD:** Create, Read, Update, Delete.
- **Seed/import:** loading the dataset CSVs into the database.
- **Foreign key:** a column that points to a row in another table (e.g., `project_id`).

## 12. Screen reference (from the PDF's sample screenshots)

Match these screens (layout and fields), using our own data and values.

- **Login:** email, password, "Remember me", Login button, Register link, left dark panel with the BugFlow logo and tagline. After login, a brief **"Login Successful"** screen shows the role and "Token: Generated (JWT)" with a **Go to Dashboard** button. Never display the token itself.
- **Register:** Full Name, Email, Password, Confirm Password. No role field (new accounts are TESTER).
- **Layout:** dark navy sidebar, top bar with notification bell (decorative) and user menu (shows name/role, Logout), white content area, colored badges for status and priority.
- **Priority badge:** shows the label and code, e.g. "Critical (P0)", "High (P1)", "Medium (P2)", "Low (P3)". Stored value stays P0–P3.
- **Issue list:** search box ("Search by title or ID"), filters (Project, Type, Status, Priority) and a **Clear** link; columns ID, Title, Project, Type, Priority, Severity, Status, Assigned To, Actions (view / edit / delete); footer "Showing x–y of N issues" and page numbers.
- **Create Issue:** Project*, Title*, Description*, Issue Type*, Severity*, Priority*, Assign To (developers only), Status (locked to Open on create).
- **Edit Issue:** same fields, Issue ID shown read-only.
- **Assign Issue (modal):** Issue ID (read-only) and Assign To. The PDF mock also shows an optional comment box; skip it, because comments are out of scope.
- **Issue Details:** ID, priority badge, title, status dropdown with **Update Status** button, meta fields (project, type, priority, severity, assignee, created/updated dates), tabs Description / Comments / History (the last two are placeholders), Edit and Delete buttons.
- **Delete confirmation modal:** "Are you sure you want to delete this issue?" with the issue ID and title.
- **My Issues (Developer):** tabs All / Open / In Progress / Resolved plus a search box.
- **Reports** and **Database:** as described in section 7.
