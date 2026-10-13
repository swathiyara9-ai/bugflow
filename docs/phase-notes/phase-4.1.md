# Phase 4.1 – Dashboard, filters, reports, system status (backend only)

## 1. Goal in one sentence

Add the "Analyze" step of BugFlow's backend: role-scoped dashboard numbers,
search/filters/ordering on the issue list, an Issue Summary report with a CSV
export, and an admin-only database status card — all verified by tests.

## 2. What was built, in plain words

Think of a school report-card office. Every teacher (role) may only see the
students (issues) in their own class. Phase 4.1 adds three things:

- A **magnifying glass on the issue list**: `GET /api/issues/` now answers
  `?search=` (title or issue id) and exact filters (project, type, status,
  priority, severity, assigned_to, created_by — with the friendly value `me`)
  plus `?ordering=`. Filters combine with AND, and an unknown value simply
  returns an empty list instead of an error.
- A **wall board per role** (`GET /api/dashboard/summary/`): an ADMIN sees the
  whole school (totals, 5 newest issues, 5 newest users), a PROJECT_MANAGER
  only their own projects, a DEVELOPER only issues assigned to them, a TESTER
  only issues they reported. All five statuses are always in the answer, with
  0 when none.
- A **printed report** (`GET /api/reports/issue-summary/` for ADMIN and PM,
  with the same numbers as a downloadable CSV at
  `/reports/issue-summary/export/`) and a **connection card**
  (`GET /api/system/status/`, ADMIN only) that shows where the database lives
  but NEVER the password.

## 3. How it works step by step

```
Browser/Postman
   |  GET /api/issues/?search=payment&status=Open  (JWT header)
   v
core/urls.py  ->  issues/urls.py  ->  IssueListCreateView
   1. permission: IsAuthenticated (401 without a token)
   2. get_queryset(): _scoped_queryset(user)   <-- DEVELOPER only sees assigned
   3. DjangoFilterBackend  ->  IssueFilterSet  (exact filters, "me" supported)
   4. SearchFilter         ->  title / issue_id, icontains
   5. OrderingFilter       ->  ?ordering= (default newest first)
   6. PageNumberPagination -> 20 rows per page
   v
JSON  {"count": 2, "results": [...]}

GET /api/dashboard/summary/  ->  DashboardSummaryView  ->  issues/analytics.py
   role ADMIN   -> counts (DB COUNT) + by_status (GROUP BY) + 5 newest x2
   role PM      -> managed projects (GROUP BY with filtered Counts)
   role DEV/TESTER -> only their own issues, same aggregation
   v
JSON shaped exactly like architecture.md section 6

GET /api/reports/issue-summary/[?project=PRJ-001]
   -> IsAdminOrPM (DEVELOPER/TESTER get 403)
   -> analytics.report_queryset(user, project)  <-- PM scoped to own projects
   -> total + by_type + by_status + 50 newest rows

GET /api/reports/issue-summary/export/
   -> same roles and filters, ALL rows, csv.writer into memory
   -> cells starting with = + - @ get a leading quote (CSV injection guard)
   -> HttpResponse(content_type="text/csv") with a download filename

GET /api/system/status/
   -> IsAdmin (others 403)
   -> settings.DATABASES["default"]: name, user, host, port
   -> application_port = the port of the CURRENT request (request.get_port())
   -> the password key is never read, so it can never appear
```

## 4. Files created or changed

- `backend/issues/filters.py` – NEW: `IssueFilterSet` (django-filter) with the
  seven exact filters; every filter is a CharFilter on purpose so an unknown
  value matches nothing (empty list) instead of erroring; `assigned_to` /
  `created_by` accept `me`.
- `backend/issues/analytics.py` – NEW: the ONE place for all aggregated
  numbers — `counts_by_status`, `counts_by_type`, the four role builders,
  `dashboard_summary`, `report_queryset` (role scoping for reports) and
  `report_rows`.
- `backend/issues/views.py` – CHANGED: `IssueListCreateView` gained
  filter/search/ordering attributes (reusing `_scoped_queryset` unchanged);
  added `DashboardSummaryView`, `IssueReportView`, `IssueReportExportView`,
  `REPORT_CSV_COLUMNS` and the `_csv_safe` CSV-injection guard.
- `backend/issues/urls.py` – CHANGED: added routes for
  `dashboard/summary/`, `reports/issue-summary/` and
  `reports/issue-summary/export/`.
- `backend/core/views.py` – CHANGED: added the ADMIN-only `system_status`
  view (health check untouched).
- `backend/core/urls.py` – CHANGED: added `system/status/`.
- `backend/issues/tests.py` – CHANGED: new shared fixture `Phase41Data`
  (8 known issues) + 53 new tests (filters, dashboard, reports, CSV).
- `backend/core/tests.py` – CHANGED: `SystemStatusTests` (4 tests).
- `docs/postman/BugFlow_M1.postman_collection.json` – CHANGED: 10 new
  requests for the new endpoints and the filter examples (variables only).
- `docs/phase-notes/phase-4.1.md` – NEW: this file.

## 5. Key concepts explained simply

- **FilterSet (django-filter)** – a small class that turns query-string
  parameters into `queryset.filter(...)` calls. Filters AND together.
- **SearchFilter vs filters** – `?search=` is fuzzy (contains, either column);
  the exact filters match one whole value.
- **Scoping** – the role rule runs FIRST (`get_queryset` /
  `report_queryset`), filters run AFTER, so a filter can never widen what a
  DEVELOPER or PM is allowed to see.
- **Aggregation / GROUP BY** – `values("x").annotate(n=Count(...))` asks the
  database "count per group" and returns ~1 row per group, instead of loading
  750 issues into Python.
- **`F()` expression** – a way to say "use this column" inside a query
  (e.g. `status_name=F("status__state_name")` turns the foreign key into a
  readable name inside SQL).
- **CSV injection** – Excel can execute a cell that starts with `=`, `+`, `-`
  or `@`; prefixing the cell with a quote makes it plain text.
- **assertNumQueries** – a test helper that counts the SQL statements of one
  request, proving the dashboard uses a small fixed number of queries.



## 6. Commands used and what each one does

```powershell
cd S:\bugflow\backend
# The ONLY verification command allowed in this phase (uses a TEMPORARY
# database, never the real bugflow_db):
.\venv\Scripts\python.exe manage.py test
```

`manage.py test` builds an empty test database, runs every `*test*.py`
module (auth, issues CRUD, status workflow, import_dataset AND the new
Phase 4.1 tests), then drops the test database again. Nothing in the real
database is created or changed.

## 7. How to verify, with the real results

1. Run the command above. Real output at the end of the run:

```
Ran 154 tests in 206.969s

OK
```

2. Before this phase the suite showed `Ran 97 tests in 84.364s — OK`, so the
   57 new tests all pass and the earlier 97 tests still pass (no behaviour
   was broken).
3. (Owner, manually – not done by the assistant because the rules forbid
   touching the real database): start the backend, log in as the Admin demo
   user and call `GET /api/dashboard/summary/`; with the imported dataset it
   must show `total_issues` 750 and by_status 114 / 135 / 66 / 134 / 301 (the
   import tests already assert those exact counts on the test database).

## 8. Tests added (names) and the real result

All in `backend/issues/tests.py` and `backend/core/tests.py`; all passed in
the run above (154 tests, OK).

- `IssueFilterTests` (23) – `test_search_by_title_is_case_insensitive`,
  `test_search_by_issue_id`, `test_search_without_match_returns_empty_list`,
  `test_filter_project`, `test_filter_issue_type`,
  `test_filter_status_by_state_name`, `test_filter_priority`,
  `test_filter_severity`, `test_filter_assigned_to_user_id`,
  `test_filter_created_by_user_id`, `test_filters_combine_with_and`,
  `test_assigned_to_me`, `test_created_by_me`,
  `test_unknown_values_return_empty_list_not_error`,
  `test_default_ordering_is_newest_first`, `test_ordering_created_date`,
  `test_ordering_updated_date`, `test_ordering_priority_ascending`,
  `test_ordering_issue_id`, `test_unknown_ordering_field_falls_back_to_default`,
  `test_developer_scoping_still_enforced_with_filters`,
  `test_developer_filter_for_someone_elses_issues_is_empty`,
  `test_developer_search_is_scoped_to_assigned`.
- `DashboardSummaryTests` (13) – `test_requires_login_401`,
  `test_admin_numbers`, `test_admin_recent_issues_are_the_5_newest`,
  `test_admin_recent_users_are_the_5_highest_ids`,
  `test_pm_numbers_and_project_overview`,
  `test_pm_excludes_unmanaged_projects`,
  `test_pm_with_no_projects_gets_zeros_and_empty_list`,
  `test_developer_numbers`,
  `test_developer_counts_exclude_other_developers_issues`,
  `test_tester_numbers`, `test_tester_counts_only_own_reports`,
  `test_all_five_statuses_present_for_every_role`,
  `test_dashboard_uses_a_small_fixed_number_of_queries`
  (assertNumQueries: ADMIN 7, PM 5, DEVELOPER 4, TESTER 4 — with 28 issues
  in the database, so the count does not grow per issue).
- `IssueReportTests` (13) – `test_admin_totals_and_breakdowns`,
  `test_total_equals_sum_of_by_type_and_by_status`,
  `test_rows_are_newest_first_with_all_fields`,
  `test_rows_are_capped_at_50_newest`, `test_project_filter_admin`,
  `test_project_filter_unknown_project_is_empty`,
  `test_pm_sees_only_managed_project_issues`,
  `test_pm_project_filter_only_managed_projects`,
  `test_pm_without_projects_gets_an_empty_report`,
  `test_developer_gets_403`, `test_tester_gets_403`,
  `test_developer_gets_403_on_csv_export`, `test_requires_login_401`.
- `ReportCSVTests` (4) – `test_csv_header_and_row_count`,
  `test_csv_returns_all_matching_rows_for_pm`, `test_csv_project_filter`,
  `test_csv_injection_cells_are_prefixed_with_quote`.
- `SystemStatusTests` (4, core/tests.py) –
  `test_admin_200_with_expected_fields`, `test_non_admin_roles_get_403`,

## 9. Problems hit and how they were fixed

1. **First baseline run "failed" with exit code 1** although the tests were
   fine — the import command prints its summary to stderr and Windows
   PowerShell turns stderr lines into errors in the pipeline. Fixed by
   re-running and writing the output to a file: `Ran 97 tests … OK`.
2. **`core/tests.py` import error (SyntaxError)** — the new test class was
   inserted at line 133, but the import lines added just before shifted the
   file down, so the insert landed in the middle of the last old test method.
   Fixed by restoring the broken `test_unassigned_all_open` assertion and
   removing the duplicated lines, then re-running the whole suite (OK).
3. **GROUP BY pitfall (found by reading, prevented in code)** — the Issue
   model has a default ordering (`-created_date`), and PostgreSQL would add
   those ordering columns to the GROUP BY of `values(...).annotate(...)`,
   making every count come out as 1. Fixed with `qs.order_by()` (clears the
   ordering) before every aggregation, with a comment in `counts_by_status`.
4. **Annotation name clash** — `annotate(status=...)` is illegal because
   `status` is already a field on Issue (Django raises ValueError). Fixed by
   naming the alias `status_name` and renaming it to `status` in Python for
   the 5-row lists.

## 10. Five likely mentor questions with short answers

1. **How do you know a DEVELOPER cannot see other people's issues through the
   new filters?** Because `get_queryset()` applies `_scoped_queryset(user)`
   first and the filters run on top of that already-filtered queryset. The
   tests `test_developer_scoping_still_enforced_with_filters` and
   `test_developer_filter_for_someone_elses_issues_is_empty` prove it.
2. **Why doesn't `?status=Banana` return an error?** Every filter is a
   CharFilter, so any string is a legal filter value; "Banana" simply matches
   no row and the list comes back empty — which is what Phase 4.1 asked for.
3. **Why does by_status always contain five keys, even with 0?** So the
   dashboard chart never misses a slice. `counts_by_status` builds the dict
   from a fixed list of the five statuses and fills the missing ones with 0.
4. **How do you prove the dashboard is fast with 750 issues?** All numbers are
   single GROUP BY / COUNT queries in the database, and
   `test_dashboard_uses_a_small_fixed_number_of_queries` asserts a fixed
   number of SQL statements (7 for ADMIN) even after adding extra issues.
5. **Can the CSV download run code in Excel or leak anything?** No: it
   contains only the report fields, and any cell starting with `=`, `+`, `-`
   or `@` is prefixed with a quote so Excel shows text instead of executing a
   formula (`test_csv_injection_cells_are_prefixed_with_quote`).

## 11. What to show in the demo (screenshots to take)

1. Postman: `GET /api/issues/?search=payment&status=Open` (Admin token) —
   filtered JSON with `"count"`.
2. Postman: the same request with a DEVELOPER token where the filter would
   match someone else's issue — empty `count` (scoping proof).
3. `GET /api/dashboard/summary/` as each of the four roles — four different
   shapes; Admin shows 750 total and by_status 114/135/66/134/301 after the
   real import.
4. `GET /api/reports/issue-summary/` as Admin and as a PM; then `?project=`
   with a project the PM does NOT manage — empty result.
5. The CSV export downloaded and opened in Excel (header row + rows; create
   an issue whose title starts with `=` first to show it is neutralised).
6. `GET /api/system/status/` as Admin — connection card with NO password
   anywhere.
7. The terminal showing `Ran 154 tests … OK`.

  `test_without_token_401`, `test_response_never_contains_a_password`.
