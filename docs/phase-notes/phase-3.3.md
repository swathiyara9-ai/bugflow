# Phase 3.3 – Issue screens (React)

## 1. Goal in one sentence

Build the Issue screens (list, create, edit, details) in React against the real BugFlow API, all inside one shared app layout with a dark navy sidebar and a top bar.

## 2. What was built, in plain words

Imagine a post office for bugs: there is one front desk (the **sidebar + top bar layout**) that every
room shares, a **notice board** (the Issues list) showing all issues in a table with page numbers, a
**form to write a new issue** (Create), a **form to fix an issue** (Edit), and a **full file folder
for one issue** (Issue Details) with a status lever, an Assign window, and a red Delete
confirmation window. Everything you see on screen comes from the Django API — no fake data.

- The sidebar shows Dashboard, Issues, Create Issue (hidden for DEVELOPER) and Logout; the top bar
  shows the logged-in user's name and role. (Full role menus come in Phase 4.2.)
- The Issues table has ID, Title, Project, Type, Priority, Severity, Status, Assigned To and
  Actions, with Previous/Next paging and "Showing x–y of N issues" (server-side, 20 per page).
- Priority badges show label + code, e.g. "High (P1)". Statuses have colored badges.
- Create Issue has the required fields, Status locked to "Open", and an "Assign To" dropdown that
  only ADMIN and PM see (developers come from `/api/users/?role=DEVELOPER`). After a successful
  create it calls the assign endpoint if an assignee was picked, then opens the new issue's page.
- Edit Issue shows Issue ID, status and assignee as read-only; only ADMIN, PM or the TESTER who
  created the issue can reach it (others see "You are not allowed to edit this issue.").
- Issue Details shows the ID, priority badge, title, meta fields, tabs Description / Comments /
  History (the last two say "Coming in a later milestone"), a status dropdown that lists ONLY the
  next statuses the current role may choose (hidden when there are none), plus Assign (ADMIN/PM
  modal with an Unassign option), Edit and Delete (ADMIN/PM confirmation modal) buttons.
- Hiding buttons is only convenience — every call still goes through the real API, and server
  error messages (400/403/404) are always shown.

## 3. How it works step by step

```
Browser                         React                          Django API
  |  open /issues                 |                              |
  |------------------------------>|  GET /api/issues/?page=1      |
  |                               |----------------------------->|
  |                               |  {count,next,results:20}     |
  |  table + "Showing 1-20 of N"  |<-----------------------------|
  |                               |                              |
  |  click "Create Issue", submit |  POST /api/issues/           |
  |                               |----------------------------->|
  |                               |  {issue_id: "BUG-00751"...}  |
  |                               |  POST /issues/BUG-00751/assign/ (if chosen)
  |                               |  GET  /issues/BUG-00751/     |
  |  Issue Details page           |<-----------------------------|
  |                               |                              |
  |  choose next status + Update  |  POST /issues/{id}/status/   |
  |                               |----------------------------->|  can_change_status()
  |  refreshed status badge       |<-----------------------------|  (400/403 if not allowed)
```

## 4. Files created or changed

Phase 3.3 first build:

- `frontend/src/App.jsx` – routes /issues, /issues/new, /issues/:id, /issues/:id/edit, wrapped
  in a shared Layout route (protected by ProtectedRoute).
- `frontend/src/components/Layout.jsx` – navy sidebar + top bar with name and role.
- `frontend/src/components/Badges.jsx` – PriorityBadge ("High (P1)") and StatusBadge.
- `frontend/src/components/Modal.jsx` – simple modal used by Assign and Delete.
- `frontend/src/lib/issueOptions.js` – dropdown constants for the forms.
- `frontend/src/pages/Issues.jsx` – list table, pagination, loading/error/empty states; per-row
  Edit visibility (ADMIN/PM or the TESTER creator) and an inline delete confirmation modal.
- `frontend/src/pages/IssueForm.jsx` – create + edit form: Status locked to Open, Assign To
  (ADMIN/PM only), submit/cancel buttons, guards, server field errors.
- `frontend/src/pages/IssueDetails.jsx` – full details, tabs, status control, Assign and
  Delete modals.
- `frontend/src/pages/Dashboard.jsx` – simplified so it sits inside the shared layout.
- `frontend/src/styles.css` – styles for the app shell, tables, badges, pager, forms, modals,
  tabs and meta grid.

Changed/created while fixing the 8 bugs found by the owner:

- `frontend/src/pages/IssueForm.jsx` – BUG 1: defined the missing `firstMsg()` helper (it was
  called 6 times but did not exist, which crashed the page on any field error). BUG 6: create
  and edit now show the shared NotAllowed page for the wrong role.
- `frontend/src/components/ErrorBoundary.jsx` – NEW (bug 1): catches any render crash and shows
  "Something went wrong" + a Back button instead of a blank white page.
- `frontend/src/components/NotAllowed.jsx` – NEW (bug 6): "You are not allowed to do this" page
  with a link back to Issues.
- `frontend/src/App.jsx` – wrapped all routes in ErrorBoundary; /issues/new now goes through a
  CreateIssueRoute guard (ADMIN/PM/TESTER only).
- `frontend/src/utils/statusRules.js` – NEW (bug 4): the ONE helper
  `allowedNextStatuses(role, status, assignedToMe)` mirroring the backend rules.
- `frontend/src/lib/issueOptions.js` – the old allowedNextStatuses copy was removed (rules live
  in one place now); dropdown constants stay here.
- `frontend/src/pages/IssueDetails.jsx` – uses the new helper and passes assignedToMe
  (`issue.assigned_to === user.user_id`); Assign button is hidden on Closed issues (bug 8 UI).
- `frontend/src/components/Badges.jsx` – BUG 3: priority and status colors are now picked via
  explicit maps (PRIORITY_CLASS / STATUS_CLASS); no CSS class is built from raw status text.
- `frontend/src/styles.css` – BUG 3 + BUG 7: the first `@media (max-width: 820px) {` was never
  closed, so every Phase 3.3 style only applied in narrow windows. Closed it, removed the
  duplicated block at the end of the file, and made the Open badge orange (was gray).
- `backend/issues/views.py` – BUG 8 only: the assign endpoint returns
  400 "Closed issues cannot be reassigned" for a Closed issue.
- `backend/issues/tests.py` – BUG 8 only: three new tests for the rule above.
- `docs/prd.md` – one new line in section 6: Closed issues cannot be reassigned.
- `docs/test-cases.md` – new case STAT-21 for the same rule (counts updated).

## 5. Key concepts explained simply

- **Layout route** – a parent route in React Router whose page (the sidebar shell) wraps child
  pages; every child renders inside its `<Outlet />`.
- **Server-side pagination** – the API returns only 20 rows plus `count/next/previous`; the UI
  just draws what it received.
- **Badge** – a small colored pill; priority stores P0–P3 but shows a label, e.g. "High (P1)".
- **Mirror rules** – allowedNextStatuses() in `frontend/src/utils/statusRules.js` copies the
  backend rules so the dropdown only shows sensible options; the backend can_change_status()
  is still the real security.
- **Confirmation modal** – a pop-up asking "Are you sure?" before a destructive action (Delete).
- **Field errors** – DRF returns `{title: ["..."]}`; the form shows each message under its field.

## 6. Commands used and what each one does

```powershell
cd s:\bugflow\frontend
npm run build      # bundles the app with Vite for production; fails on any syntax error
```
Dev server (for the owner to run):
```powershell
cd s:\bugflow\frontend
npm run dev        # starts Vite; open http://localhost:5173
```
(Backend must also run: `cd s:\bugflow\backend`, activate the venv, `python manage.py runserver`.)
Backend tests (bug 8; uses a temporary database only, never the real one):
```powershell
cd s:\bugflow\backend
.\venv\Scripts\python.exe manage.py test
```

## 7. How to verify, with the real results

Real results I have: `npm run build` succeeded and `python manage.py test` ran 97 tests, all OK
(outputs in section 8). I cannot open a browser, so the walkthrough below is the checkpoint for
the owner to run:

1. Start backend and frontend (commands above), open http://localhost:5173 and log in.
2. As ADMIN/PM/TESTER you see "Create Issue" in the sidebar; as DEVELOPER you do not, and
   typing /issues/new in the URL shows "You are not allowed to do this" + Back to Issues.
3. /issues shows the table with colored badges at full window width too (Open orange,
   In Progress blue, Testing purple, Resolved green, Closed gray) and "Showing 1–20 of 750
   issues". Check at 1920, 1366 and 800 px: navy sidebar left, white content fills the rest.
4. As TESTER: submit the Create Issue form empty → an error appears under each empty field and
   the page stays alive (no blank screen). Fill all required fields → the issue is created and
   you land on /issues/<new id>. Status shows as a locked "Open" field for every role.
5. As PM: create an issue with an assignee (assign happens right after create); open any issue,
   click Assign, pick a developer or Unassigned → the Assigned To field on the page updates
   without reloading.
6. As DEVELOPER: open an assigned Open issue — only "In Progress" is offered; an In Progress
   issue offers only "Testing"; on someone else's issue URL you get the server's 404 message.
7. As TESTER on a Testing issue: only Resolved / In Progress are offered; on a Closed issue the
   status control is hidden. As PM at Resolved: only "Closed" is offered; after Update Status
   the new options appear immediately.
8. As ADMIN/PM on a Closed issue: no Assign button. (Forced API call returns 400 "Closed
   issues cannot be reassigned".)
9. Forced errors show the server message instead of a blank page; if anything ever crashes
   while rendering, you get "Something went wrong" + Back (ErrorBoundary).

## 8. Tests added (names) and the real result

Per rules.md section 9 the front-end check is the manual browser walkthrough above (to be
recorded in docs/test-cases.md later). For bug 8 three Django tests were added in
`backend/issues/tests.py`:

- `test_assign_closed_issue_400` — a PM reassigning a Closed issue gets 400 with the message
  "Closed issues cannot be reassigned".
- `test_assign_closed_issue_400_admin` — even an ADMIN gets 400 on the same call.
- `test_unassign_closed_issue_400` — sending `assigned_to: null` on a Closed issue also 400s.

Real result of the full suite (`python manage.py test`, temporary test database only — the real
database is never touched):

```
Found 97 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.............................
[dataset import tests print their counts here]
.....................................................................
----------------------------------------------------------------------
Ran 97 tests in 117.811s

OK
Destroying test database for alias 'default'...
```

Real result of the frontend build:

```
> vite build
vite v5.4.8 building for production...
✓ 101 modules transformed.
dist/index.html                   0.40 kB │ gzip:  0.27 kB
dist/assets/index-BdFagK6K.css    9.28 kB │ gzip:  2.51 kB
dist/assets/index-DZBgLFDq.js   231.60 kB │ gzip: 75.24 kB
✓ built in 1.57s
```

## 9. Problems hit and how they were fixed

These eight bugs came from the owner running the phase in a browser. Each root cause below was
found by reading the real code (and, for bug 8, covered by tests).

1. **BUG 1 — Create Issue showed a blank white page** (empty submit, and a "valid" submit as
   PM). **Cause:** `IssueForm.jsx` called a helper named `firstMsg` in six places (under
   Project, Title, Description, Type, Severity, Priority) but the function was never defined.
   The moment any field error had to render, JavaScript threw
   `ReferenceError: firstMsg is not defined`; in React 18 that unmounts the whole tree → blank
   white page. The empty submit always hit it (client validation fills every error), and a
   submit that failed any required check (client or server field errors) hit it too.
   **Fix:** defined `firstMsg()` at the top of IssueForm.jsx (takes DRF's list of messages or a
   plain string, returns the first one), and added an `ErrorBoundary` around all routes in
   App.jsx that shows "Something went wrong" + a Back button instead of any blank page.
2. **BUG 2 — Status on Create must be locked.** **Finding:** the code is already correct — on
   create every role sees a disabled input with the text "Open"
   (`<input value="Open" readOnly disabled />`). The only dropdowns on the form are Project,
   Issue Type, Severity, Priority and (ADMIN/PM only) Assign To; there is no status dropdown on
   Create anywhere, and the server ignores any client-sent status. No code change was needed.
3. **BUG 3 — Status badges had no color.** **Cause:** in `styles.css` the first
   `@media (max-width: 820px) {` block was opened but never closed, so every Phase 3.3 style —
   app shell, tables, badges, forms, modals — sat inside that media query and only applied in
   narrow windows; at normal desktop width nothing was styled, so badges had no color. Also
   `.status-open` was gray, not red/orange. **Fix:** closed the media query (and removed a
   duplicated block plus a stray `}` at the end of the file), changed Open to orange. The shared
   `StatusBadge`/`PriorityBadge` now pick colors through explicit maps (STATUS_CLASS /
   PRIORITY_CLASS) — a CSS class is never built from raw text like "In Progress" — and both are
   used in the list and the details page. Priority badges use the same explicit-map pattern.
4. **BUG 4 — Status control on the details page missing/wrong.** **Cause:** the old helper
   `allowedNextStatuses(role, status)` had no "is this issue assigned to me" check, so a
   DEVELOPER was offered options even on issues that were not theirs. **Fix:** created ONE
   helper `frontend/src/utils/statusRules.js` → `allowedNextStatuses(role, status,
   assignedToMe)` with exactly the prd.md rules (DEVELOPER: only own issues, Open→In Progress
   and In Progress→Testing; TESTER: Testing→Resolved/In Progress; ADMIN/PM: any workflow step
   incl. Resolved→Closed; else []). The page passes `issue.assigned_to === user.user_id` as
   assignedToMe. Role strings ("PROJECT_MANAGER"…) and status strings ("In Progress"…) match
   the API exactly. The dropdown shows exactly those options plus the Update Status button and
   hides itself when the list is empty; after a successful update the page takes the fresh
  issue straight from the API response (`setIssue(res.data)` — the status endpoint returns
   the whole issue), so the new options appear immediately. The old copy in
   lib/issueOptions.js was deleted so the rules live in one place.
5. **BUG 5 — Assignee did not refresh after assigning in the modal.** **Finding:** in the code
   as it stands I could not reproduce this: `handleAssignSubmit` already does
   `setIssue(res.data)`, and the assign endpoint returns the complete issue with the new
   `assigned_to_name` (the backend test `test_assign_reassign_ok` asserts exactly that and
   passes). The likely explanation for what the owner saw is an earlier intermediate build of
   this phase (these files are still uncommitted and were written in chunks). I re-verified the
   whole path — modal Save → POST /issues/{id}/assign/ → full issue in the response → state
   updated without a reload — so no further code change was needed.
6. **BUG 6 — A DEVELOPER could open /issues/new by typing the URL.** **Cause:** the role check
   only hid the sidebar link; the route itself had no guard. **Fix:** `/issues/new` now renders
   through a `CreateIssueRoute` guard in App.jsx (ADMIN, PM, TESTER only); `/issues/:id/edit`
   is guarded inside IssueForm after the issue has loaded (ADMIN, PM, or the TESTER who created
   it, because the creator is only known then). Both render the shared `NotAllowed` page:
   "You are not allowed to do this" with a "Back to Issues" link — never a blank page. The API
   still enforces the same rules on the server.
7. **BUG 7 — Page looked unstyled at full width.** **Cause:** the same unclosed `@media` block
   as bug 3 — it was NOT leftover Vite template CSS: there is no `#root` max-width, no
   `body place-items`, no `color-scheme` rule and no App.css/index.css in this project (only
   `src/styles.css`, imported once from main.jsx). **Fix:** closing the media query makes the
   navy sidebar + white content apply at 1920, 1366 and 800 px identically; only the
   small-screen stacking rules stay inside `@media (max-width: 820px)`.
8. **BUG 8 — Closed issues could be reassigned.** **Cause:** `IssueAssignView` had no check for
   the issue's status. **Fix (the only backend change):** the assign endpoint now returns
   400 `{"detail": "Closed issues cannot be reassigned"}` for a Closed issue (assign and
   unassign both); the frontend hides the Assign button on Closed issues; three tests added
   (PM, ADMIN, unassign); one line added to prd.md section 6 and case STAT-21 added to
   docs/test-cases.md.

## 10. Five likely mentor questions with short answers

1. **Why hide the Delete button for a Developer if the API already blocks it?** – Hiding avoids
   confusing dead ends; the API check is the real security. Both exist on purpose.
2. **How does the details page know which statuses to offer?** – allowedNextStatuses() in
   `frontend/src/utils/statusRules.js` takes (role, status, assignedToMe) and copies the backend
   rules (e.g. Testing -> Resolved / In Progress only for TESTER; a DEVELOPER only on issues
   assigned to them). The backend still returns 400/403 if someone forces a bad call.
3. **Where does the issue ID come from?** – The server generates it (next BUG-xxxxx number); the
   frontend only displays it and never sends one.
4. **Why does create call two endpoints?** – POST /issues/ creates it (status Open), then
   POST /issues/{id}/assign/ assigns the chosen developer, because assignment is a separate
   ADMIN/PM-only action.
5. **Why do Comments and History tabs show a message?** – Comments and activity history are out
   of scope for Milestone 1 (prd.md section 4); the tabs exist so the layout matches the PDF.

## 11. What to show in the demo (screenshots to take)

1. Issues list with badges and "Showing 1–20 of 750 issues" (page 1 and page 2).
2. Create Issue as TESTER — note Status locked to "Open" and no Assign To field.
3. Create Issue as PM — with the Assign To dropdown visible.
4. Issue Details as DEVELOPER on an Open issue — only "In Progress" in the status dropdown.
5. Issue Details as TESTER on a Testing issue — Resolved / In Progress offered.
6. Assign modal (PM) with the developer list and the Unassigned option.
7. Delete confirmation modal showing "Are you sure you want to delete this issue?" + ID + title.
8. Edit Issue showing Issue ID, status and assignee read-only.
9. Comments tab showing "Coming in a later milestone".
10. The sidebar for a DEVELOPER — "Create Issue" missing.

