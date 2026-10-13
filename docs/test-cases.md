# BugFlow – Milestone 1 Test Cases

> Used in Day 5 (Phase 5.1) and as a quick check at every phase checkpoint.
> Fill in **Actual** and **Status** (Pass / Fail / Blocked) while testing. Log every failure in the Bug Log at the end, fix it, and re-test.

## How to use this file

**Preconditions (unless a case says otherwise):**
- A fresh `python manage.py import_dataset` has been run (20 users, 8 projects, 5 workflow states, 750 issues).
- You have one demo account per role. The import command prints one email per role; the password is `DEMO_PASSWORD` from `.env`.
  - Admin: `<admin email>`, PM: `<pm email>`, Developer: `<dev email>`, Tester: `<tester email>`
- Backend at `http://localhost:8000`, frontend at `http://localhost:5173`.
- **Baseline numbers** (e.g., 750 issues) apply to a fresh import. After you create or delete issues, adjust the expected numbers or re-import.

**Tools:** Postman or the browser for API checks, pgAdmin or `psql` for database checks, `python manage.py test` for automated checks.

**Status codes:** 200/201 success, 400 bad input or invalid transition, 401 not logged in, 403 role not allowed, 404 not found.

---

## A. Setup and Database (Day 1)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| DB-01 | Health check | GET `/api/health/` without a token | 200, `{"status":"ok","database":"connected"}` | | |
| DB-02 | Tables exist | Open pgAdmin, database `bugflow_db` | Tables for users, projects, workflow states and issues exist | | |
| DB-03 | Import row counts | Run `import_dataset`; count rows | 20 users, 8 projects, 5 workflow states, 750 issues | | |
| DB-04 | Import is idempotent | Run `import_dataset` a second time | Counts unchanged, no errors | | |
| DB-05 | Status counts | Group issues by status | Open 114, In Progress 135, Testing 66, Resolved 134, Closed 301 | | |
| DB-06 | Foreign keys valid | Check issues for missing project, creator, assignee | None missing | | |
| DB-07 | Unassigned issues | Count issues with no assignee | 66, all with status Open | | |
| DB-08 | Passwords hashed | Look at the password column of any user | Starts with an algorithm prefix (e.g. `pbkdf2_sha256$`), never the plain demo password | | |
| DB-09 | BOM handled | Check imported IDs and the import log | IDs look like `USR-001`, `BUG-00001` (no hidden character), no import errors | | |
| DB-10 | Duplicate links | Check issues with `is_duplicate = true` | 20 issues, each `duplicate_of` points to an existing issue | | |

## B. Authentication (Day 2)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| AUTH-01 | Register valid user | POST `/api/auth/register/` with name, new email, strong password, matching confirm | 201; new user has role TESTER | | |
| AUTH-02 | Register duplicate email | Register again with the same email | 400, readable message | | |
| AUTH-03 | Client cannot choose role | Register with `"role":"ADMIN"` in the body | Account is created as TESTER | | |
| AUTH-04 | Password mismatch | Different password and confirm password | 400 / form error | | |
| AUTH-05 | Weak password | Password `123` | 400, readable message | | |
| AUTH-06 | Admin login | Login with the Admin demo account | 200; access + refresh tokens; `user.role` = ADMIN | | |
| AUTH-07 | Project Manager login | Same for PM | `role` = PROJECT_MANAGER | | |
| AUTH-08 | Developer login | Same for Developer | `role` = DEVELOPER | | |
| AUTH-09 | Tester login | Same for Tester | `role` = TESTER | | |
| AUTH-10 | Wrong password | Valid email, wrong password | 401, readable message, no tokens | | |
| AUTH-11 | Unknown email | Email that does not exist | 401, same message as AUTH-10 (do not reveal which part was wrong) | | |
| AUTH-12 | Empty fields | Submit login with empty email/password | 400 / form validation message | | |
| AUTH-13 | `me` without token | GET `/api/auth/me/` with no token | 401 | | |
| AUTH-14 | `me` with token | GET `/api/auth/me/` with a valid token | 200, user info, **no password or hash** | | |
| AUTH-15 | Invalid token | Send a random or expired token | 401; the frontend redirects to login | | |
| AUTH-16 | Refresh | POST `/api/auth/refresh/` with a valid refresh token | 200, new access token | | |
| AUTH-17 | Logout | Click Logout, then open `/dashboard` directly | Redirected to login; no protected data visible | | |
| AUTH-18 | Deactivated user | Admin deactivates a user; that user logs in | Login rejected | | |

## C. Role-Based Access Control (server side)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| ROLE-01 | Developer lists users | Developer token, GET `/api/users/` | 403 | | |
| ROLE-02 | Tester lists users | Tester token, GET `/api/users/` | 403 | | |
| ROLE-03 | PM and users | PM token: GET `/api/users/` then GET `/api/users/?role=DEVELOPER` | First 403, second 200 (developer list for assignment) | | |
| ROLE-04 | Admin manages users | Admin creates a user and changes a role | 201 then 200 | | |
| ROLE-05 | Non-admin changes a role | PM token, PATCH a user's role | 403 | | |
| ROLE-06 | Project create | Developer, Tester, PM each POST `/api/projects/` | Developer 403, Tester 403, PM 201 | | |
| ROLE-07 | Developer creates issue | Developer token, POST `/api/issues/` | 403 | | |
| ROLE-08 | Tester deletes issue | Tester token, DELETE an issue | 403 | | |
| ROLE-09 | Assign permission | Developer and Tester call `/assign/` | Both 403 | | |
| ROLE-10 | No token | Call any protected endpoint without a token | 401 | | |
| ROLE-11 | Reports permission | Developer and Tester GET `/api/reports/issue-summary/` | Both 403 | | |
| ROLE-12 | System status permission | PM, Developer, Tester GET `/api/system/status/` | All 403 | | |
| ROLE-13 | Developer sees only own issues | Developer token, GET `/api/issues/` | Count equals issues assigned to that developer (check in DB) | | |
| ROLE-14 | Developer opens another's issue | Developer token, GET an issue assigned to someone else | 404 (not visible) | | |
| ROLE-15 | Tester edits others' issue | Tester A PATCHes an issue created by Tester B | 403 | | |
| ROLE-16 | Direct URL as wrong role | Developer opens `/users`, `/reports`, `/database` in the browser | Redirected or blocked; the API calls return 403 | | |

## D. Issue CRUD (Day 3)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| ISS-01 | Admin creates issue | POST with all required fields | 201; status Open; `created_by` = Admin; ID is the next `BUG-xxxxx` (e.g. `BUG-00751` on a fresh import) | | |
| ISS-02 | Tester creates issue | Same as Tester | 201 | | |
| ISS-03 | PM creates issue | Same as PM | 201 | | |
| ISS-04 | Missing title | Omit `title` | 400 with a field error on `title` | | |
| ISS-05 | Invalid severity | `severity = "Urgent"` | 400 | | |
| ISS-06 | Invalid priority | `priority = "P9"` | 400 | | |
| ISS-07 | Invalid project | `project = "PRJ-999"` | 400 | | |
| ISS-08 | Status ignored on create | Send `status = "Closed"` | Issue is created as Open | | |
| ISS-09 | Unique IDs | Create two issues quickly one after another | Two different, sequential IDs | | |
| ISS-10 | List and pagination | Admin GET `/api/issues/` | `count` 750, 20 results per page, `next` link | | |
| ISS-11 | Retrieve | GET one issue by ID | All fields returned | | |
| ISS-12 | Retrieve missing | GET `BUG-99999` | 404 | | |
| ISS-13 | Edit by PM | PATCH title, severity, priority | 200; values updated; `updated_date` changes | | |
| ISS-14 | Tester edits own issue | Tester PATCHes an issue they created | 200 | | |
| ISS-15 | Status not editable via PATCH | PATCH with `status` field | Status unchanged (rejected or ignored) | | |
| ISS-16 | Delete by PM | DELETE an issue, then GET it | 204, then 404 | | |
| ISS-17 | Delete by Admin | Same as Admin | 204 | | |
| ISS-18 | Delete missing | DELETE `BUG-99999` | 404 | | |

## E. Assignment and Status Workflow (Day 3)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| STAT-01 | Assign | PM assigns an unassigned Open issue to a Developer | 200; `assigned_to` set | | |
| STAT-02 | Reassign | Admin reassigns to another Developer | 200 | | |
| STAT-03 | Assign to non-developer | Assign to a Tester user | 400 | | |
| STAT-04 | Assign to inactive user | Assign to a deactivated Developer | 400 | | |
| STAT-05 | Unassign | `assigned_to = null` | 200; issue unassigned | | |
| STAT-06 | Developer Open → In Progress | Developer on own assigned issue | 200 | | |
| STAT-07 | Developer In Progress → Testing | Same developer | 200 | | |
| STAT-08 | Developer on someone else's issue | Developer changes status of an issue not assigned to them | 404 (or 403) | | |
| STAT-09 | Developer Testing → Resolved | Developer tries | 403 | | |
| STAT-10 | Tester Testing → Resolved | Tester verifies the fix | 200; `resolved_date` = today | | |
| STAT-11 | Tester Testing → In Progress | Tester rejects the fix | 200 | | |
| STAT-12 | Tester Open → In Progress | Tester tries | 403 | | |
| STAT-13 | PM Resolved → Closed | PM closes | 200 | | |
| STAT-14 | Dev/Tester close issue | Developer and Tester try Resolved → Closed | Both 403 | | |
| STAT-15 | Skip a step | Open → Resolved | 400 with a clear message | | |
| STAT-16 | Open → Closed | Admin tries | 400 | | |
| STAT-17 | Closed is final | Closed → Open | 400 | | |
| STAT-18 | Resolved is final (this milestone) | Resolved → In Progress | 400 | | |
| STAT-19 | Same status | Open → Open | 400 | | |
| STAT-20 | Invalid status name | `status = "Done"` | 400 | | |
| STAT-21 | Closed issue cannot be reassigned | PM (or Admin) assigns or unassigns a Closed issue | 400, message "Closed issues cannot be reassigned"; the Assign button is hidden in the UI | | |

## F. Dashboards (Day 4)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| DASH-01 | Admin numbers | Log in as Admin | Total Users 20, Total Projects 8, Total Issues 750; Open 114, In Progress 135, Testing 66, Resolved 134, Closed 301 | | |
| DASH-02 | Cards add up | Add Open + In Progress + Testing + Resolved + Closed | Equals Total Issues | | |
| DASH-03 | PM dashboard | Log in as PM | My Projects = projects this PM manages; issue counts = issues in those projects (verify with a DB query) | | |
| DASH-04 | Developer dashboard | Log in as Developer | Assigned Issues and status counts = issues assigned to them (DB query) | | |
| DASH-05 | Tester dashboard | Log in as Tester | Reported Issues = issues created by them (DB query); Testing/Resolved/Closed match | | |
| DASH-06 | Recent lists | Look at Recent Issues / Recent Users / My Assigned Issues / Recent Reported | Newest first, a small fixed number of rows, data matches the DB | | |
| DASH-07 | Donut chart | Compare chart with the cards | Slices equal status counts | | |
| DASH-08 | After create | Admin creates an issue, reloads the dashboard | Total +1, Open +1 | | |
| DASH-09 | After status change | Move an issue Open → In Progress | Open −1, In Progress +1 | | |
| DASH-10 | After delete | Delete an issue | Total −1 and its status count −1 | | |

## G. Search, Filter, Pagination, List Pages (Day 4)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| FIL-01 | Search by ID | Search `BUG-00005` | Exactly 1 result | | |
| FIL-02 | Search by title word | Search a word from a known title (any letter case) | Every result contains that word in title (or ID) | | |
| FIL-03 | No results | Search `zzzzzz` | Friendly empty-state message, no error | | |
| FIL-04 | Filter by status | Status = Open (Admin) | 114 issues | | |
| FIL-05 | Filter by priority | Priority = P0 (Admin) | 26 issues | | |
| FIL-06 | Filter by type | Type = Technical Debt (Admin) | 30 issues | | |
| FIL-07 | Filter by project | Pick a project | Count equals a DB count for that project | | |
| FIL-08 | Combined filters | Status = Open + Priority = P0 | Count equals a DB query with both conditions | | |
| FIL-09 | Clear | Click Clear | All filters reset; full list returns | | |
| FIL-10 | Pagination | Admin, no filters | 38 pages; page 2 differs from page 1; last page shows 10 rows | | |
| FIL-11 | URL keeps filters | Apply filters, refresh the page | Filters and page still applied | | |
| FIL-12 | Developer scope | Developer applies any filter | Only their assigned issues ever appear | | |
| FIL-13 | My Issues tabs | Developer: All / Open / In Progress / Resolved tabs | Counts match the DB for that developer | | |
| FIL-14 | My Tests | Tester opens My Tests | Only issues with status Testing (66 on a fresh import) | | |
| FIL-15 | Reported Issues | Tester opens Reported Issues | Only issues created by that tester | | |

## H. Reports (Admin, PM)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| REP-01 | By type | Open Reports as Admin | Bug 561, Feature Request 73, Enhancement 57, Technical Debt 30, Support Ticket 29 (total 750) | | |
| REP-02 | By status | Same page | Matches the dashboard status counts | | |
| REP-03 | Project filter | Choose a project | Charts and table update to that project | | |
| REP-04 | CSV export | Click Export CSV, open in Excel | File downloads; header row present; row count equals the table | | |
| REP-05 | PM access | PM opens Reports | Page works | | |
| REP-06 | Wrong roles | Developer and Tester try `/reports` | No menu item; direct URL blocked; API 403 | | |

## I. Database Page and System (Admin)

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| SYS-01 | Tables view | Admin opens Database | Tabs Users, Projects, Issues, Workflow States show paginated data | | |
| SYS-02 | Connection card | Same page | PostgreSQL, db name, username, host, port, "Django application is running on port 8000" | | |
| SYS-03 | No secrets | Inspect the response of `/api/system/status/` (browser dev tools) | No password, no secret key, no token | | |
| SYS-04 | Non-admin blocked | PM, Developer, Tester | No menu item; API 403 | | |
| SYS-05 | Health is public | GET `/api/health/` with no token | 200 | | |

## J. Security

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| SEC-01 | No hashes in responses | Check `users`, `me`, and an issue's assignee data | No `password` field anywhere | | |
| SEC-02 | `.env` not in Git | Run `git ls-files` and look for `.env` | `.env` not listed; `.env.example` is | | |
| SEC-03 | Tampered token | Edit one character of the token and call `me` | 401 | | |
| SEC-04 | SQL injection attempt | Search for `' OR 1=1 --` | Normal "no results"/matching behavior, no server error | | |
| SEC-05 | Script in a title | Create an issue titled `<script>alert(1)</script>` | Shown as plain text everywhere, no popup | | |
| SEC-06 | Token not shown | Look at the Login Successful screen | Shows "Token: Generated (JWT)" text only | | |
| SEC-07 | CORS | Call the API from a different origin (optional) | Blocked unless the origin is the frontend origin | | |

## K. UI and Navigation

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| UI-01 | Admin menu | Log in as Admin | Dashboard, Projects, Issues, Users, Reports, Database, Settings, Logout | | |
| UI-02 | PM menu | Log in as PM | Dashboard, Projects, Issues, Sprints, Reports, Logout | | |
| UI-03 | Developer menu | Log in as Developer | Dashboard, My Issues, Projects, Comments, Logout | | |
| UI-04 | Tester menu | Log in as Tester | Dashboard, Report Issue, Reported Issues, My Tests, Issues, Logout | | |
| UI-05 | Navigation | Click each menu item | Correct page opens; active item highlighted | | |
| UI-06 | Placeholders | Open Sprints, Comments, Settings | "Coming in a later milestone" | | |
| UI-07 | Loading state | Reload a list page on a slow connection | Loading indicator, then data | | |
| UI-08 | Backend down | Stop the Django server, reload | Friendly error message, no blank crash | | |
| UI-09 | Badges | Look at the issue list | Priority shows label + code, e.g. "High (P1)"; statuses are colored | | |
| UI-10 | Delete confirmation | Click delete, then Cancel | Modal appears; Cancel keeps the issue | | |
| UI-11 | Form validation | Submit the Create Issue form empty | Required-field messages shown | | |
| UI-12 | Edit form | Open Edit Issue | Issue ID read-only; other fields prefilled | | |

## L. End-to-End Demo Flow

| ID | Test case | Steps | Expected result | Actual | Status |
|---|---|---|---|---|---|
| E2E-01 | Full lifecycle | 1) Tester creates an issue. 2) PM assigns a Developer. 3) Developer: In Progress, then Testing. 4) Tester: Resolved. 5) PM: Closed. 6) Admin checks the dashboard. | Each step succeeds in the UI; the issue ends Closed; dashboard counts change correctly; the row is visible in PostgreSQL | | |
| E2E-02 | Forbidden action | As Developer, try an admin-only action | Menu hidden; forced URL or API call gives 403 | | |
| E2E-03 | Data persists | Restart backend and frontend, log in again | Created data is still there | | |

---

## Automated tests required (Django `APITestCase`)

| Area | Must cover |
|---|---|
| Import | Counts, idempotency, status counts, FK integrity (DB-03 to DB-07, DB-10) |
| Auth | AUTH-01 to AUTH-05, AUTH-06 to AUTH-11, AUTH-13, AUTH-14 |
| Permissions | ROLE-01 to ROLE-15 |
| Issues | ISS-01 to ISS-18 |
| Status and assignment | STAT-01 to STAT-21 |
| Dashboard and reports | DASH-01 to DASH-05, REP-01, REP-02, REP-06 |
| Filters | FIL-01 to FIL-08, FIL-12 |

Command: `python manage.py test` (all must pass before Day 5 sign-off).

## Results summary

| Section | Total cases | Pass | Fail | Blocked |
|---|---|---|---|---|
| A. Setup and Database | 10 | | | |
| B. Authentication | 18 | | | |
| C. Role-based access | 16 | | | |
| D. Issue CRUD | 18 | | | |
| E. Assignment and status | 21 | | | |
| F. Dashboards | 10 | | | |
| G. Search and filter | 15 | | | |
| H. Reports | 6 | | | |
| I. Database page | 5 | | | |
| J. Security | 7 | | | |
| K. UI and navigation | 12 | | | |
| L. End to end | 3 | | | |

## Bug Log

| # | Test ID | What went wrong | Cause | Fix | Re-test result |
|---|---|---|---|---|---|
| 1 | | | | | |
