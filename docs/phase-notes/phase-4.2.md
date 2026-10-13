# Phase 4.2 – Role dashboards and navigation (frontend)

## 1) Goal in one sentence
Give each of the 4 roles its own dashboard and menu, using only real data from the Phase 4.1 API.

## 2) What was built, in plain words, with a simple real-life analogy
The `/dashboard` page now shows a different "report card" per role: an ADMIN sees totals for everything plus recent issues and users; a PROJECT_MANAGER sees only their projects; a DEVELOPER sees only assigned work; a TESTER sees only reported work. Think of a school noticeboard with four coloured sections — each student only reads their own section, but the board is the same wall. Also: role menus in the sidebar, `/projects` (read-only table), `/users` (ADMIN, role dropdown), `/my-issues` (DEVELOPER tabs), `/reported-issues` and `/my-tests` (TESTER), one `/coming-soon` placeholder for Sprints/Comments/Settings, and route guards so a wrong role sees the existing "not allowed" page.

## 3) How it works step by step (a small text diagram of the flow)
```
login -> GET /dashboard/summary/ (JWT attached by api client)
  -> {role: "ADMIN" | "PROJECT_MANAGER" | ...}  (field names exactly as the API returns)
  -> Dashboard.jsx picks AdminDashboard / PmDashboard / DeveloperDashboard / TesterDashboard
  -> cards (SummaryCard, ADMIN+PM status cards link to /issues?status=X)
  -> Admin+PM: DonutChart (recharts) with total in the middle + tables
Sidebar: Layout.jsx MENUS[role]; RoleRoute guards /users /database /reports /my-issues /reported-issues /my-tests
```

## 4) Files created or changed, each with a one-line purpose
- `frontend/src/pages/Dashboard.jsx` — rewrote placeholder: 4 role dashboards from API fields.
- `frontend/src/components/SummaryCard.jsx` (new) — one stat tile; a link when `to` is given.
- `frontend/src/components/Charts.jsx` (new) — DonutChart + CountBarChart (recharts only).
- `frontend/src/components/Layout.jsx` — full role menus; no double-highlight; bell + name/role + Logout top bar.
- `frontend/src/auth/RoleRoute.jsx` (new) — wrong role gets the NotAllowed page.
- `frontend/src/pages/Projects.jsx` (new) — read-only projects table, all roles.
- `frontend/src/pages/Users.jsx` (new) — ADMIN table + role dropdown that PATCHes.
- `frontend/src/pages/MyIssues.jsx`, `ReportedIssues.jsx`, `MyTests.jsx` (new) — thin pages over the reusable table.
- `frontend/src/pages/ComingSoon.jsx` (new) — Sprints/Comments/Settings placeholder.
- `frontend/src/App.jsx` — new routes + guards; no standalone Create Issue menu (button lives on Issues page).
- `frontend/src/pages/Issues.jsx` — added "+ Create Issue" button for ADMIN/PM/TESTER only.
- `frontend/package.json` — added recharts 2.12.7 (approved chart library).

## 5) Key concepts explained simply (a mini glossary for this phase)
- **Role dashboard:** same URL, different content per role, decided by the API's `role` field.
- **Donut chart:** a ring showing shares (e.g. issues per status) with the total in the middle.
- **Route guard:** a wrapper that shows the page or the "not allowed" page by role (hiding is convenience; the API is the real lock).
- **recharts:** the one approved chart library (architecture.md section 8).

## 6) Commands used and what each one does
- `npm install recharts@2.12.7 --save-exact` — added the approved chart library, pinned version.
- `npm run build` — production build to prove everything compiles (see 7).
- `git status --short` — listed changed/new files only (no commit made).

## 7) How to verify, with the real results
- `npm run build` real output: `✓ 911 modules transformed`, `dist/assets/index-B4F-peUi.css 11.50 kB`, `dist/assets/index-BXnu8ogD.js 636.99 kB`, `✓ built in 5.30s` — success, only a chunk-size hint about recharts (harmless).
- Browser walkthrough (owner's step): log in as each role at `http://localhost:5173`, open `/dashboard` — ADMIN cards then donut + Recent Issues/Recent Users; PM cards + Project Overview; DEVELOPER cards + My Assigned Issues; TESTER cards + Recent Reported Issues. Sidebar matches prd.md section 7; `/users` as DEVELOPER shows "not allowed".

## 8) Tests added (names) and the real result
No automated tests: rules.md section 9 keeps the frontend check manual for these phases. Backend untouched (154 backend tests from Phase 4.1 not re-run; no backend file changed). Build = the green check (5.30s, success).

## 9) Problems hit and how they were fixed
- Dashboard/Reports/Database used CSS classes (`stat-grid`, `two-col`, `donut-wrap`, `banner-success`, `filter-bar`…) that did not exist in `styles.css` — added one plain-CSS block per component plus the 800px stack rule.
- No backend blockers: all needed endpoints already existed from Phase 4.1, so no backend change was needed (and none was made).

## 10) Five likely mentor questions with short answers
1. "How does the dashboard know my role?" — The API returns `role` in `/dashboard/summary/`; the page renders that branch.
2. "Can a DEVELOPER open /users by typing the URL?" — No: RoleRoute shows "not allowed", and the API would 403 anyway.
3. "Where do the numbers come from?" — All from the API (database aggregation); zero hard-coded data.
4. "Why recharts?" — It is the one chart library architecture.md allows.
5. "What do ADMIN/PM status cards do?" — They link to `/issues?status=<name>`, which the issues table reads from the URL.

## 11) What to show in the demo (screenshots to take)
All four dashboards, each role's sidebar, `/users` role dropdown, `/my-issues` tabs, and the "not allowed" page for a wrong role.
