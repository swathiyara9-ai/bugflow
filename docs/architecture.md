# BugFlow – Architecture (Milestone 1)

> Companion to `prd.md`. PRD = what/why. This file = how it is built.
> Keep it simple: this must be explainable by a student in a mentor evaluation.

---

## 1. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Backend framework | Django + Django REST Framework (DRF) | Built-in users, ORM, migrations; DRF gives REST APIs quickly |
| Database | PostgreSQL (`bugflow_db`) | Relational DB the project calls for |
| Auth | `djangorestframework-simplejwt` | JWT login with role claim |
| Filtering/search | `django-filter` + DRF `SearchFilter` | Issue list search and filters |
| Frontend | React (Vite) | Matches the PDF mockups, JWT works naturally |
| Config | `python-dotenv` / `django-environ` | Secrets in `.env` |
| API testing | Postman + Django tests (`APITestCase`) | Day 3 and Day 5 testing |
| DB driver | `psycopg[binary]` (or `psycopg2-binary`) | Django ↔ PostgreSQL |

Do not add other major libraries without asking.

## 2. How the pieces connect

```
React (Vite)  ──HTTP + JWT──▶  Django REST API  ──ORM──▶  PostgreSQL
 (browser UI)                  (views, serializers,        (bugflow_db)
                                permissions)
```

Request flow for "assign an issue":
1. React sends `POST /api/issues/BUG-00005/assign/` with the JWT in the `Authorization: Bearer <token>` header.
2. Django checks the token (authentication) and the user's role (permission class).
3. The view validates the data (serializer) and updates the issue through the ORM.
4. PostgreSQL stores the change; the API returns JSON; React refreshes the screen.

## 3. Folder structure

```
bugflow/
├── backend/
│   ├── manage.py
│   ├── .env                 # NOT committed
│   ├── .env.example         # committed, no secrets
│   ├── requirements.txt
│   ├── config/              # settings.py, urls.py, wsgi/asgi
│   ├── accounts/            # custom User model, register/login, user management, role permissions
│   ├── projects/            # Project model + API
│   ├── issues/              # Issue + WorkflowState models, issue API, status rules, dashboard summary
│   ├── core/                # shared permission classes, pagination, error helpers
│   ├── data/                # the CSV files (users, projects, workflow_states, issues)
│   └── tests/               # API tests per area
├── frontend/
│   ├── package.json
│   └── src/
│       ├── api/             # axios/fetch client, attaches JWT
│       ├── auth/            # login, register, auth context, route guards
│       ├── components/      # Sidebar, Navbar, SummaryCard, IssueTable, StatusBadge...
│       ├── pages/           # Login, Register, Dashboard, Issues, IssueForm, IssueDetails, Projects, Users
│       └── App.jsx
└── docs/                    # prd.md, architecture.md, rules.md, phases.md, test-cases.md, screenshots
```

## 4. Database design

Primary keys are the **dataset's text IDs** (not auto numbers).

### `accounts_user` (custom user model — set `AUTH_USER_MODEL` BEFORE the first migration)
| Column | Type | Notes |
|---|---|---|
| user_id | varchar(20) PK | e.g. `USR-001` |
| display_name | varchar | |
| email | varchar, unique | **login identifier** |
| password | varchar | hashed by Django |
| role | varchar | ADMIN / PROJECT_MANAGER / DEVELOPER / TESTER |
| is_active | bool | maps dataset `active` |

### `projects_project`
| Column | Type | Notes |
|---|---|---|
| project_id | varchar PK | `PRJ-001` |
| project_name | varchar | |
| description | text | |
| created_date | date | |
| project_manager | FK → user (null ok) | dataset `project_manager_id` |
| lifecycle_status | varchar | e.g. ACTIVE |

### `issues_workflowstate` (lookup table)
| Column | Type | Notes |
|---|---|---|
| state_id | varchar PK | `ST-01` |
| state_name | varchar, unique | Open, In Progress, Testing, Resolved, Closed |
| sequence | int | 1–5 |
| terminal | bool | true for Resolved, Closed |

### `issues_issue`
| Column | Type | Required in form? |
|---|---|---|
| issue_id | varchar PK (`BUG-00001`) | auto-generated |
| title | varchar | **yes** |
| description | text | **yes** |
| issue_type | choice: Bug, Feature Request, Enhancement, Support Ticket, Technical Debt | **yes** |
| severity | choice: Critical, High, Medium, Low | **yes** |
| priority | choice: P0, P1, P2, P3 | **yes** |
| status | FK → WorkflowState (`to_field=state_name`) | default Open |
| project | FK → Project | **yes** |
| assigned_to | FK → user, null | no (blank = unassigned) |
| created_by | FK → user | set from logged-in user |
| created_date, updated_date | date | auto |
| resolved_date | date, null | set when status becomes Resolved |
| component, environment | varchar, null | no |
| steps_to_reproduce, expected_result, actual_result | text, null | no |
| business_impact | choice (Critical/High/Medium/Low), null | no |
| resolution_summary, root_cause | text/varchar, null | no (filled for Resolved/Closed in dataset) |
| resolution_time_hours | float, null | no |
| reopen_count | int, null | no |
| is_duplicate | bool, default false | no |
| duplicate_of | self-FK → issue, null | no |
| sprint_id | varchar, null | plain text for now (sprints table is a later milestone) |

Relationships: User 1—N Issue (created_by, assigned_to); Project 1—N Issue; Issue → WorkflowState (status); Issue → Issue (duplicate_of).
Add indexes on `status`, `priority`, `project`, `assigned_to`.
Use `on_delete=PROTECT` for status/project/created_by so data cannot disappear silently; `SET_NULL` for assigned_to.

## 5. Authentication and authorization

- **Login:** `POST /api/auth/login/` with `{email, password}` → `{access, refresh, user:{user_id, display_name, email, role}}`. The access token carries the `role` claim.
- **Token lifetime:** access ≈ 30 min, refresh ≈ 1 day (configurable).
- **Register:** `POST /api/auth/register/` → creates a **TESTER**. Role cannot be supplied by the client.
- **Protected by default:** DRF `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]`; only login/register are public.
- **Role permission classes** in `core/permissions.py`: `IsAdmin`, `IsAdminOrPM`, `IsDeveloper`, `IsTester`, plus per-action rules from the permission matrix in `prd.md`.
- **Developer visibility:** the issue queryset for a DEVELOPER is filtered to `assigned_to = request.user`.
- **Frontend guards hide menus, but the server is the real security.** Every rule must be enforced in the API.

## 6. API endpoints

All under `/api/`. Lists are paginated (`?page=`, size 20).

| Method & path | Purpose | Who |
|---|---|---|
| POST `auth/register/` | Register (TESTER) | public |
| POST `auth/login/` | Login, get JWT | public |
| POST `auth/refresh/` | New access token | any |
| GET `auth/me/` | Current user + role | any |
| GET/POST `users/` , GET/PATCH/DELETE `users/{id}/` | Manage users | ADMIN |
| GET `users/?role=DEVELOPER` | Developer list for assignment dropdown | ADMIN, PM |
| GET/POST `projects/` , GET/PATCH `projects/{id}/` | Projects | read: all, write: ADMIN/PM |
| GET `workflow-states/` | Status list | any |
| GET `issues/` | List with `?search=&project=&issue_type=&status=&priority=&severity=&assigned_to=` | by role |
| POST `issues/` | Create | ADMIN, PM, TESTER |
| GET `issues/{id}/` | Details | by role |
| PATCH `issues/{id}/` | Edit details | ADMIN, PM, TESTER (own) |
| DELETE `issues/{id}/` | Delete | ADMIN, PM |
| POST `issues/{id}/assign/` | `{assigned_to}` | ADMIN, PM |
| POST `issues/{id}/status/` | `{status}` | per transition rules |
| GET `health/` | Minimal check: `{"status":"ok","database":"connected"}` | public |
| GET `dashboard/summary/` | Role-specific dashboard data (shapes below) | any (scoped by role) |
| GET `reports/issue-summary/` | `by_type`, `by_status`, detail rows; optional `?project=` | ADMIN, PM |
| GET `reports/issue-summary/export/` | Same rows as a CSV download | ADMIN, PM |
| GET `system/status/` | DB type, name, username, host, port, app status/port (**never the password**) | ADMIN |

Status endpoint rule: validate the transition against the allowed list in `prd.md` AND the caller's role; otherwise 400 (invalid transition) or 403 (role not allowed). When status becomes Resolved, set `resolved_date` to today.

Error format: `{"detail": "human readable message"}` or field errors from the serializer.

`dashboard/summary/` response (always has `role`; the rest depends on the role):

```json
// ADMIN
{"role":"ADMIN","total_users":20,"total_projects":8,"total_issues":750,
 "by_status":{"Open":114,"In Progress":135,"Testing":66,"Resolved":134,"Closed":301},
 "recent_issues":[{"issue_id":"...","title":"...","issue_type":"...","status":"...","priority":"..."}],
 "recent_users":[{"display_name":"...","email":"...","role":"..."}]}

// PROJECT_MANAGER (issues in projects they manage)
{"role":"PROJECT_MANAGER","my_projects":3,"total_issues":0,"by_status":{},
 "project_overview":[{"project_name":"...","total_issues":0,"open":0,"in_progress":0}]}

// DEVELOPER (issues assigned to them)
{"role":"DEVELOPER","assigned_issues":0,"by_status":{},
 "my_assigned_issues":[{"issue_id":"...","title":"...","priority":"...","status":"..."}]}

// TESTER (issues they reported)
{"role":"TESTER","reported_issues":0,"by_status":{},
 "recent_reported_issues":[{"issue_id":"...","title":"...","severity":"...","status":"..."}]}
```
(Every count is scoped by role, as in `prd.md` section 7.)

`reports/issue-summary/` response: `{"by_type":{"Bug":561,...},"by_status":{...},"rows":[{issue_id,title,issue_type,priority,status,assigned_to,created_date}]}`.

## 7. Dataset import

A Django management command: `python manage.py import_dataset` reads CSVs from `backend/data/`.

Rules:
- Open files with `encoding="utf-8-sig"` (BOM).
- **Order:** workflow_states → users → projects → issues (foreign keys need parents first).
- Idempotent: use `update_or_create` on the text primary key; running twice must not duplicate rows (count stays 20 / 8 / 5 / 750).
- Blank cells → `NULL`; dates → `date`; `is_duplicate` → bool; `reopen_count` → int; `resolution_time_hours` → float.
- Users: set one demo password (from `.env`, e.g. `DEMO_PASSWORD`) using Django's hashing (`set_password`); never store it plain.
- Insert issues with `bulk_create` in batches; `duplicate_of_issue_id` points to an earlier issue, so insert issues in file order (or fix links in a second pass).
- After import, print counts per table and status counts; they must match the PRD (750 issues; Open 114, In Progress 135, Testing 66, Resolved 134, Closed 301).
- `sprints.csv`, `resolution_suggestions.csv` and the ML script are **not** imported in Milestone 1.

## 8. Frontend design

Routes: `/login`, `/login-success`, `/register`, `/dashboard`, `/issues`, `/issues/new`, `/issues/:id`, `/issues/:id/edit`, `/projects`, `/users` (admin), `/my-issues` (developer), `/reported-issues` and `/my-tests` (tester), `/reports` (admin, PM), `/database` (admin), `/coming-soon` (placeholder for Sprints, Comments, Settings).

- Store the JWT in memory plus `localStorage` (acceptable for a student project; note the trade-off in docs); attach it via an API client interceptor; on 401 try refresh, else go to login.
- A `ProtectedRoute` component checks login and role; the Sidebar renders menus by role (see `prd.md`).
- Visual style follows the PDF mockups: dark navy sidebar, white content area, colored status/priority badges, summary cards, donut chart, issue table with search + filter bar + pagination.
- Chart library: `recharts` (only if needed for the donut).

## 9. Configuration (`.env.example`)

```
DJANGO_SECRET_KEY=change-me
DJANGO_DEBUG=True
DB_NAME=bugflow_db
DB_USER=postgres
DB_PASSWORD=change-me
DB_HOST=localhost
DB_PORT=5432
JWT_ACCESS_MINUTES=30
JWT_REFRESH_DAYS=1
DEMO_PASSWORD=change-me
CORS_ALLOWED_ORIGINS=http://localhost:5173
```

## 10. Testing approach

- **Automated:** Django `APITestCase` per area (auth, permissions, issues CRUD, status transitions, dashboard counts, import command).
- **Manual:** a Postman collection for every endpoint, plus a browser walkthrough of the demo flow in `prd.md` §10.
- `test-cases.md` (created later) lists each case with expected result and a place to record actual result and pass/fail.

## 11. Known limits (be honest in docs)

- Data is synthetic; descriptions often disagree with the `environment` column.
- No sprints, comments, history, attachments, AI features in this milestone.
- Resolved/Closed are terminal here; a reopen flow is future work.
