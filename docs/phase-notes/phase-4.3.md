# Phase 4.3 – Search, filters, pagination on the issues table (frontend)

## 1) Goal in one sentence
One reusable issues table with server-side search, filters and pagination, driven by the URL.

## 2) What was built, in plain words, with a simple real-life analogy
`components/IssuesTable.jsx` is the single table used by `/issues`, `/my-issues`, `/reported-issues` and `/my-tests` (the last three pass fixed filters like `assigned_to=me`). On `/issues` it shows a "Search by title or ID" box plus Project/Type/Status/Priority dropdowns and a Clear link. Like a library catalogue: you type, the librarian (server) fetches only matching books, and the page number is written on a slip (the URL) so a refresh keeps your place.

## 3) How it works step by step (a small text diagram of the flow)
```
type in box -> wait ~400 ms (debounce) -> search text written to ?search= in URL (page reset to 1)
URL (?page ?search ?project ?issue_type ?status ?priority + fixedFilters)
  -> GET /issues/ with those params (Phase 4.1 backend does the filtering)
  -> request counter: a slow old reply is ignored if a newer request already left
  -> table + "Showing x–y of N issues" + Previous/Next; empty -> "No issues found"
My Issues tabs (All/Open/In Progress/Resolved) write ?status=; Clear link removes search+filters+tabs
View/Edit/Delete buttons keep the prd.md role rules (API enforces for real)
```

## 4) Files created or changed, each with a one-line purpose
- `frontend/src/components/IssuesTable.jsx` (new) — the ONE table: URL-driven search/filters/page, debounce, stale-response guard, actions, delete modal.
- `frontend/src/pages/Issues.jsx` — heading + "+ Create Issue" button, then the table with filter bar + search.
- `frontend/src/pages/MyIssues.jsx` — fixed `assigned_to=me` + status tabs + search.
- `frontend/src/pages/ReportedIssues.jsx` — fixed `created_by=me`.
- `frontend/src/pages/MyTests.jsx` — fixed `status=Testing`.
- `frontend/src/styles.css` — `.filter-bar`, `.search-input`, `.filter-select`, `.clear-link` styles.

## 5) Key concepts explained simply (a mini glossary for this phase)
- **Server-side filtering:** the browser sends words, the database finds matches (fast for 750+ rows).
- **Debounce (~400 ms):** wait until typing pauses before asking the server, so we don't spam it per keystroke.
- **Stale response:** an old slow answer arriving after a newer one — ignored via a request counter.
- **URL query string:** `?search=…&status=…&page=2` — the view's memory; refresh-safe and shareable.

## 6) Commands used and what each one does
- `npm run build` — proves the table and pages compile (same green build as 4.2/4.4: 911 modules, 5.30s).
- `git status --short` — confirmed only frontend + notes changed.

## 7) How to verify, with the real results
- Build: success (`✓ built in 5.30s`), no errors.
- Browser (owner's step at `http://localhost:5173/issues`): search "payment"; set Status=Open + Priority=P0; change page — "Showing x–y of N issues" updates; refresh keeps filters; Clear resets; `My Issues` tabs filter; empty search shows "No issues found".

## 8) Tests added (names) and the real result
No automated tests (frontend manual-check rule). Backend filter tests from Phase 4.1 already cover search/filters/ordering server-side. Build green.

## 9) Problems hit and how they were fixed
- None in this phase: the Phase 4.1 filter API (`search`, `project`, `issue_type`, `status`, `priority`, paginated `results`/`count`/`next`/`previous`) matched the table's needs exactly, so no backend change was needed.

## 10) Five likely mentor questions with short answers
1. "Why one table component?" — Same columns/actions everywhere; fixed filters specialise it; one place to fix bugs.
2. "Why debounce?" — Fewer server calls; smoother typing.
3. "What if two requests race?" — The counter drops the older reply.
4. "Why keep filters in the URL?" — Refresh/back-button safe and shareable links.
5. "Who enforces Developer scoping?" — The server (`assigned_to=request.user` first); filters can only narrow.

## 11) What to show in the demo (screenshots to take)
Filtered list (Status=Open + Priority=P0), a search result, page 2 with "Showing x–y of N", `My Issues` tabs, the "No issues found" empty state.
