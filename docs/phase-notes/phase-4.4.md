# Phase 4.4 – Reports page and Database page (frontend)

## 1) Goal in one sentence
Build the ADMIN/PM Issue Summary Report (charts + table + CSV export) and the ADMIN-only read-only Database page.

## 2) What was built, in plain words, with a simple real-life analogy
`/reports` shows "Issues by Type" (donut) and "Issues by Status" (bar chart) plus a details table noting "Showing the 50 newest of N; export for all", a project filter, and an Export CSV button. `/database` shows a green "Database Connected Successfully!" card (type, name, user, host, port, "Django application is running on port …") plus Users/Projects/Issues/Workflow States tabs. Like a shop's monthly summary (charts + full receipt book on request) and a locked stockroom window you may look through but never touch.

## 3) How it works step by step (a small text diagram of the flow)
```
Reports: ?project= in URL -> GET /reports/issue-summary/ (?project= optional)
  -> {total, by_type, by_status, rows(50 newest)} -> donut + bar + table
  -> Export CSV: GET /reports/issue-summary/export/ with responseType blob (JWT auto-attached)
     -> filename from Content-Disposition -> browser downloads the file
  -> project options: ADMIN from GET /projects/; PM from their dashboard project_overview
Database: GET /system/status/ (connection card once) + one paginated GET per tab (?page=)
  -> never shows a password (the API never returns one)
```

## 4) Files created or changed, each with a one-line purpose
- `frontend/src/pages/Reports.jsx` (new) — report page: charts, table, filter, blob CSV export.
- `frontend/src/pages/Database.jsx` (new) — connection card + 4 read-only tabs.
- `frontend/src/components/Charts.jsx` (new, shared with 4.2) — DonutChart + CountBarChart.
- `frontend/src/App.jsx` — `/reports` (ADMIN, PM) and `/database` (ADMIN) routes with guards.
- `frontend/src/components/Layout.jsx` — Reports/Database sidebar items per role.
- `frontend/src/styles.css` — report controls, banner, connection grid styles.

## 5) Key concepts explained simply (a mini glossary for this phase)
- **Blob download:** the file is fetched with the JWT header (a plain link can't do that) then saved under the server's filename.
- **Content-Disposition:** the server's "save this file as …" note; the page reads the filename from it.
- **Read-only page:** displays data with no create/edit/delete controls and no such API calls.

## 6) Commands used and what each one does
- `npm run build` — green production build (911 modules, 5.30s).
- `git status --short` — listed all changed/new files.

## 7) How to verify, with the real results
- Build real output: `✓ 911 modules transformed`, CSS 11.50 kB, JS 636.99 kB (chunk-size hint only), `✓ built in 5.30s`.
- Two crash bugs found by reading code (not by running): `const rows` after `return` in Reports.jsx and `const to` after `return` in Database.jsx — both moved above `return`; build then passed.
- Browser (owner's step): `/reports` totals match the dashboard; project filter narrows; Export CSV downloads and opens in Excel; `/database` shows the green banner + correct connection fields and 4 tabs; DEVELOPER opening `/reports` or `/database` gets "not allowed".

## 8) Tests added (names) and the real result
No automated tests (frontend manual-check rule). Server-side report/CSV/status coverage comes from the Phase 4.1 backend tests. No PDF export built (explicitly out of scope).

## 9) Problems hit and how they were fixed
- Misplaced `const` declarations after `return` in Reports.jsx and Database.jsx would have crashed both pages — fixed by moving them before `return`, verified by reading the edited ranges and by the green build.
- Missing CSS for new components — added plain styles + responsive stacking (shared fix, described in 4.2 notes).

## 10) Five likely mentor questions with short answers
1. "Why not a plain CSV link?" — It needs the Authorization header; only the API client can attach the JWT.
2. "Does the Database page show the password?" — No: the API never returns it, and the page never asks.
3. "What does a PM see in the project filter?" — Only projects from their own `project_overview`.
4. "Why '50 newest, export for all'?" — The JSON caps rows at 50; the CSV has every matching row.
5. "Can a TESTER export?" — No: route guard + API 403.

## 11) What to show in the demo (screenshots to take)
Reports charts + details table, the CSV opened in Excel, the Database green banner + each of the 4 tabs, and the "not allowed" page as DEVELOPER.
