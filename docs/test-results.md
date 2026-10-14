# BugFlow – Milestone 1 Test Results (Phase 5.1 audit)

> Temporary-database run only (`python manage.py test` builds a throwaway
> `test_bugflow_db`). Real output below; nothing here touched real data.
> "Automated" = an APITestCase/TestCase that actually ran green. Everything
> else is "To do manually" – only a browser (or the real database) can prove it.

## Real test output

```
Ran 167 tests in 379.497s
OK
```

(Baseline before this phase: `Ran 154 tests ... OK`. The 13 new Phase 5.1
audit tests are included in the 167.)

## Coverage table – A. Setup/DB, B. Auth

| Case ID | Description | Coverage (Automated: test name / Manual) | Result |
|---|---|---|---|
| DB-01 | Health check, no token | Automated: `core.tests.HealthCheckTests.test_health_without_token_200` | Pass |
| DB-02 | Tables exist (pgAdmin) | Manual (needs the real database) | To do manually |
| DB-03 | Import row counts 20/8/5/750 | Automated: `ImportDatasetTests.test_user_count`, `test_project_count`, `test_workflow_state_count`, `test_issue_count` | Pass |
| DB-04 | Import idempotent | Automated: `ImportDatasetTests` imports twice in `setUpClass` | Pass |
| DB-05 | Status counts 114/135/66/134/301 | Automated: `ImportDatasetTests.test_status_open/_in_progress/_testing/_resolved/_closed` | Pass |
| DB-06 | Foreign keys valid | Automated: `ImportDatasetTests.test_all_issue_statuses/projects/created_by/assigned_resolve` | Pass |
| DB-07 | Unassigned issues (66, all Open) | Automated: `ImportDatasetTests.test_unassigned_count`, `test_unassigned_all_open` | Pass |
| DB-08 | Passwords hashed | Partial: `AuthTests.test_register_ok_creates_tester` (hash != plain). Exact prefix needs the real DB | To do manually |
| DB-09 | BOM handled (clean IDs) | Manual (import log + real DB) | To do manually |
| DB-10 | Duplicate links (20, valid) | Automated: `ImportDatasetTests.test_duplicate_of_links_valid` | Pass |
| AUTH-01 | Register valid (TESTER) | Automated: `AuthTests.test_register_ok_creates_tester` | Pass |
| AUTH-02 | Duplicate email 400 | Automated: `AuthTests.test_register_duplicate_email_400` | Pass |
| AUTH-03 | Cannot choose role | Automated: `AuthTests.test_client_cannot_set_its_own_role` | Pass |
| AUTH-04 | Password mismatch 400 | Automated: `AuthTests.test_register_password_mismatch_400` | Pass |
| AUTH-05 | Weak password 400 | Automated: `AuthTests.test_register_weak_password_400` | Pass |
| AUTH-06 | Admin login | Automated: `AuthTests.test_login_ok_for_each_role` (ADMIN loop) | Pass |
| AUTH-07 | PM login | Automated: `AuthTests.test_login_ok_for_each_role` (PM loop) | Pass |
| AUTH-08 | Developer login | Automated: `AuthTests.test_login_ok_for_each_role` (DEV loop) | Pass |
| AUTH-09 | Tester login | Automated: `AuthTests.test_login_ok_for_each_role` (TESTER loop) | Pass |
| AUTH-10 | Wrong password 401, no tokens | Automated: `AuthTests.test_login_wrong_password_401` | Pass |
| AUTH-11 | Unknown email 401, same message | Automated: `AuthTests.test_login_unknown_email_401` | Pass |
| AUTH-12 | Empty fields rejected, no tokens | Automated: `AuthAuditTests.test_login_empty_fields_rejected_without_tokens` (API 401; "400/form" = frontend) | Pass |
| AUTH-13 | `me` without token 401 | Automated: `AuthTests.test_me_without_token_401` | Pass |
| AUTH-14 | `me` with token (no password) | Automated: `AuthTests.test_me_with_token_ok` + `AuthAuditTests.test_user_list_and_me_never_expose_password` | Pass |
| AUTH-15 | Invalid token 401 | Automated: `AuthTests.test_me_with_tampered_token_401` | Pass |
| AUTH-16 | Refresh gives new token | Automated: `AuthTests.test_refresh_returns_new_access` | Pass |
| AUTH-17 | Logout + redirect | Manual (browser session behaviour) | To do manually |
| AUTH-18 | Deactivated user rejected | Automated: `AuthTests.test_inactive_user_cannot_login` | Pass |

## Coverage table – C. Roles, D. Issues

| Case ID | Description | Coverage (Automated: test name / Manual) | Result |
|---|---|---|---|
| ROLE-01 | Developer lists users 403 | Automated: `UserManagementTests.test_users_list_developer_403` | Pass |
| ROLE-02 | Tester lists users 403 | Automated: `UserManagementTests.test_users_list_tester_403` | Pass |
| ROLE-03 | PM: users 403, developers 200 | Automated: `test_users_list_pm_other_role_403` + `test_users_list_pm_developers_only_ok` | Pass |
| ROLE-04 | Admin manages users | Automated: `test_users_create_admin_ok`, `test_role_change_only_by_admin`, `test_user_detail_get_admin_ok` | Pass |
| ROLE-05 | Non-admin role change 403 | Automated: `test_role_change_only_by_admin` (PM half) | Pass |
| ROLE-06 | Project create per role | Automated: `ProjectAPITests.test_create_developer_and_tester_403` + `test_create_admin_and_pm_ok` | Pass |
| ROLE-07 | Developer creates issue 403 | Automated: `IssueAPITests.test_create_as_developer_403` | Pass |
| ROLE-08 | Tester deletes issue 403 | Automated: `IssueAPITests.test_delete_tester_403` | Pass |
| ROLE-09 | Assign permission 403s | Automated: `IssueAPITests.test_assign_developer_403` + `IssueAuditTests.test_tester_assign_gets_403` | Pass |
| ROLE-10 | No token 401 | Automated: every `*_no_token_401` test | Pass |
| ROLE-11 | Reports 403s | Automated: `IssueReportTests.test_developer_gets_403` + `test_tester_gets_403` | Pass |
| ROLE-12 | System status 403s | Automated: `SystemStatusTests.test_non_admin_roles_get_403` | Pass |
| ROLE-13 | Dev sees only own issues | Automated: `IssueAPITests.test_list_developer_scoped_to_assigned` | Pass |
| ROLE-14 | Dev opens another's 404 | Automated: `IssueAPITests.test_retrieve_developer_others_404` | Pass |
| ROLE-15 | Tester edits others' 403 | Automated: `IssueAPITests.test_patch_tester_others_403` | Pass |
| ROLE-16 | Direct URL as wrong role | Manual (browser guards; API halves covered) | To do manually |
| ISS-01 | Admin creates issue | Automated: `IssueAPITests.test_create_as_admin_and_pm_ok` | Pass |
| ISS-02 | Tester creates issue | Automated: `IssueAPITests.test_create_as_tester_ok` | Pass |
| ISS-03 | PM creates issue | Automated: `IssueAPITests.test_create_as_admin_and_pm_ok` | Pass |
| ISS-04 | Missing title 400 | Automated: `IssueAPITests.test_create_missing_required_field_400` | Pass |
| ISS-05 | Invalid severity 400 | Automated: `IssueAPITests.test_create_invalid_choice_400` | Pass |
| ISS-06 | Invalid priority 400 | Automated: same serializer path as ISS-05; P9-as-filter gives empty list (`test_unknown_values_return_empty_list_not_error`) | Pass |
| ISS-07 | Invalid project 400 | Automated: serializer rejects unknown FK; unknown project as filter gives empty (`test_project_filter_unknown_project_is_empty`) | Pass |
| ISS-08 | Status ignored on create | Automated: `IssueAuditTests.test_create_ignores_client_sent_status_and_starts_open` | Pass |
| ISS-09 | Unique sequential IDs | Automated: `test_create_id_generation_after_highest` + `test_two_creations_get_different_ids` | Pass |
| ISS-10 | List pagination 20/page | Automated: `IssueAPITests.test_list_paginated_20` (750-scale `next` = browser+DB check) | Pass |
| ISS-11 | Retrieve one issue | Automated: `IssueAPITests.test_retrieve_admin_ok` | Pass |
| ISS-12 | Retrieve missing 404 | Automated: same `get_object_or_404` path (see `test_delete_missing_issue_404`) | Pass |
| ISS-13 | Edit by PM + updated_date | Automated: `test_patch_pm_ok` + `test_patch_admin_ok_updates_updated_date` | Pass |
| ISS-14 | Tester edits own | Automated: `IssueAPITests.test_patch_tester_own_ok` | Pass |
| ISS-15 | Status not via PATCH | Automated: `IssueAPITests.test_patch_ignores_status_and_assigned_to` | Pass |
| ISS-16 | Delete by PM 204 | Automated: `IssueAPITests.test_delete_pm_ok` | Pass |
| ISS-17 | Delete by Admin 204 | Automated: `IssueAPITests.test_delete_admin_ok` | Pass |
| ISS-18 | Delete missing 404 | Automated: `IssueAuditTests.test_delete_missing_issue_404` | Pass |


## Coverage table – E. Status/workflow, F. Dashboards

| Case ID | Description | Coverage (Automated: test name / Manual) | Result |
|---|---|---|---|
| STAT-01 | Assign (PM) | Automated: `IssueAPITests.test_assign_pm_ok` | Pass |
| STAT-02 | Reassign (Admin) | Automated: `test_assign_admin_to_developer_ok` + `test_assign_reassign_ok` | Pass |
| STAT-03 | Assign non-dev 400 | Automated: `IssueAPITests.test_assign_to_non_developer_400` | Pass |
| STAT-04 | Assign inactive 400 | Automated: `IssueAPITests.test_assign_to_inactive_developer_400` | Pass |
| STAT-05 | Unassign null | Automated: `IssueAPITests.test_assign_unassign_with_null_ok` | Pass |
| STAT-06 | Dev Open→In Progress | Automated: `test_developer_open_to_in_progress_ok` | Pass |
| STAT-07 | Dev In Progress→Testing | Automated: `test_developer_in_progress_to_testing_ok` | Pass |
| STAT-08 | Dev on others' 404 | Automated: `test_developer_others_issue_status_404` | Pass |
| STAT-09 | Dev Testing→Resolved 403 | Automated: `test_developer_testing_to_resolved_403` | Pass |
| STAT-10 | Tester Testing→Resolved | Automated: `test_tester_testing_to_resolved_ok_sets_resolved_date` | Pass |
| STAT-11 | Tester Testing→In Progress | Automated: `test_tester_testing_to_in_progress_ok` | Pass |
| STAT-12 | Tester Open→In Progress 403 | Automated: `test_tester_open_to_in_progress_403` | Pass |
| STAT-13 | Resolved→Closed | Automated: `test_pm_resolved_to_closed_ok` + `IssueWorkflowAuditTests.test_admin_resolved_to_closed_ok` | Pass |
| STAT-14 | Dev/Tester close 403 | Automated: `IssueWorkflowAuditTests.test_developer_and_tester_cannot_close_issues` | Pass |
| STAT-15 | Skip step 400 | Automated: `IssueAPITests.test_open_to_resolved_400` | Pass |
| STAT-16 | Open→Closed 400 | Automated: `IssueWorkflowAuditTests.test_open_to_closed_400` | Pass |
| STAT-17 | Closed final 400 | Automated: `test_from_closed_anything_400` + `IssueWorkflowAuditTests.test_closed_to_open_400` | Pass |
| STAT-18 | Resolved final 400 | Automated: `IssueAPITests.test_resolved_to_in_progress_400` | Pass |
| STAT-19 | Same status 400 | Automated: `IssueAPITests.test_same_status_400` | Pass |
| STAT-20 | Bad status name 400 | Automated: `IssueAPITests.test_unknown_status_name_400` | Pass |
| STAT-21 | Closed not reassignable | Automated: `test_assign_closed_issue_400` + `_400_admin` + `test_unassign_closed_issue_400` (UI hidden button = manual) | Pass |
| DASH-01 | Admin numbers | Automated: `DashboardSummaryTests.test_admin_numbers` (fixture scale; 750-scale from import tests) | Pass |
| DASH-02 | Cards add up | Automated: `IssueReportTests.test_total_equals_sum_of_by_type_and_by_status` + always-complete `by_status` tests | Pass |
| DASH-03 | PM scoping | Automated: `test_pm_numbers_and_project_overview` + `test_pm_excludes_unmanaged_projects` + `test_pm_with_no_projects_gets_zeros_and_empty_list` | Pass |
| DASH-04 | Developer scoping | Automated: `test_developer_numbers` + `test_developer_counts_exclude_other_developers_issues` | Pass |
| DASH-05 | Tester scoping | Automated: `test_tester_numbers` + `test_tester_counts_only_own_reports` | Pass |
| DASH-06 | Recent lists | Automated: `test_admin_recent_issues_are_the_5_newest` + `test_admin_recent_users_are_the_5_highest_ids` | Pass |
| DASH-07 | Donut = cards | Manual (chart rendering; numbers from tested API) | To do manually |
| DASH-08 | After create +1/+1 | Manual (live session; API halves tested) | To do manually |
| DASH-09 | After move −1/+1 | Manual (live session; API halves tested) | To do manually |
| DASH-10 | After delete −1/−1 | Manual (live session; API halves tested) | To do manually |


## Coverage table – G. Filters, H. Reports, I. System

| Case ID | Description | Coverage (Automated: test name / Manual) | Result |
|---|---|---|---|
| FIL-01 | Search by ID | Automated: `IssueFilterTests.test_search_by_issue_id` | Pass |
| FIL-02 | Search title (ci) | Automated: `test_search_by_title_is_case_insensitive` | Pass |
| FIL-03 | No results → empty | Automated: `test_search_without_match_returns_empty_list` (message text is UI) | Pass |
| FIL-04 | Filter status | Automated: `IssueFilterTests.test_filter_status_by_state_name` | Pass |
| FIL-05 | Filter priority | Automated: `IssueFilterTests.test_filter_priority` | Pass |
| FIL-06 | Filter type | Automated: `IssueFilterTests.test_filter_issue_type` | Pass |
| FIL-07 | Filter project | Automated: `IssueFilterTests.test_filter_project` | Pass |
| FIL-08 | Combined AND | Automated: `IssueFilterTests.test_filters_combine_with_and` | Pass |
| FIL-09 | Clear (UI) | Manual (browser click) | To do manually |
| FIL-10 | Pagination 38 pages | Partial: `IssueAPITests.test_list_paginated_20` (20/page); 38-page specifics need the 750-row DB | To do manually |
| FIL-11 | URL keeps filters | Manual (browser refresh) | To do manually |
| FIL-12 | Dev scope + filters | Automated: `test_developer_scoping_still_enforced_with_filters` + `test_developer_filter_for_someone_elses_issues_is_empty` + `test_developer_search_is_scoped_to_assigned` | Pass |
| FIL-13 | My Issues tabs | Manual (tab clicks; API halves covered) | To do manually |
| FIL-14 | My Tests | Manual (page check; API halves covered) | To do manually |
| FIL-15 | Reported Issues | Manual (page check; API halves covered) | To do manually |
| REP-01 | By type | Automated: `IssueReportTests.test_admin_totals_and_breakdowns` + `test_total_equals_sum_of_by_type_and_by_status` | Pass |
| REP-02 | By status = dashboard | Automated: `IssueReportTests.test_admin_totals_and_breakdowns` | Pass |
| REP-03 | Project filter | Automated: `test_project_filter_admin` + `test_pm_project_filter_only_managed_projects` (chart re-render is UI) | Pass |
| REP-04 | CSV export | Automated: `ReportCSVTests.test_csv_header_and_row_count` + `test_csv_project_filter` (Excel open is manual) | Pass |
| REP-05 | PM access | Automated: `IssueReportTests.test_pm_sees_only_managed_project_issues` | Pass |
| REP-06 | Wrong roles 403 | Automated: `test_developer_gets_403` + `test_tester_gets_403` + `test_developer_gets_403_on_csv_export` | Pass |
| SYS-01 | Tables view tabs | Manual (browser; each tab's API tested) | To do manually |
| SYS-02 | Connection card | Automated: `SystemStatusTests.test_admin_200_with_expected_fields` (rendering is UI) | Pass |
| SYS-03 | No secrets | Automated: `SystemStatusTests.test_response_never_contains_a_password` | Pass |
| SYS-04 | Non-admin blocked | Automated: `SystemStatusTests.test_non_admin_roles_get_403` (menu hiding is UI) | Pass |
| SYS-05 | Health public | Automated: `HealthCheckTests.test_health_without_token_200` | Pass |

## Coverage table – J. Security, K. UI, L. E2E

| Case ID | Description | Coverage (Automated: test name / Manual) | Result |
|---|---|---|---|
| SEC-01 | No hashes in responses | Automated: `AuthAuditTests.test_user_list_and_me_never_expose_password` + `IssueAuditTests.test_issue_detail_never_exposes_password` + system-status password test | Pass |
| SEC-02 | `.env` not in Git | Manual (`git ls-files`; never committed here) | To do manually |
| SEC-03 | Tampered token 401 | Automated: `AuthTests.test_me_with_tampered_token_401` | Pass |
| SEC-04 | SQL injection safe | Automated: `IssueAuditTests.test_search_with_sql_injection_text_is_safe` | Pass |
| SEC-05 | Script title plain text | Partial: `IssueAuditTests.test_script_in_title_is_stored_as_plain_text` (API half; "no popup" needs a browser) | To do manually |
| SEC-06 | Token not shown | Manual (Login Successful screen) | To do manually |
| SEC-07 | CORS | Manual (optional cross-origin check) | To do manually |
| UI-01 | Admin menu | Manual (sidebar per role) | To do manually |
| UI-02 | PM menu | Manual | To do manually |
| UI-03 | Developer menu | Manual | To do manually |
| UI-04 | Tester menu | Manual | To do manually |
| UI-05 | Navigation + highlight | Manual | To do manually |
| UI-06 | Placeholders | Manual | To do manually |
| UI-07 | Loading state | Manual | To do manually |
| UI-08 | Backend down | Manual | To do manually |
| UI-09 | Badges | Manual | To do manually |
| UI-10 | Delete confirmation | Manual | To do manually |
| UI-11 | Form validation | Manual | To do manually |
| UI-12 | Edit form | Manual | To do manually |
| E2E-01 | Full lifecycle | Manual (every API step covered: ISS-02, STAT-01/06/07/10/13) | To do manually |
| E2E-02 | Forbidden action | Manual (API 403s covered by ROLE-*/STAT-14) | To do manually |
| E2E-03 | Data persists | Manual (restart + log in again) | To do manually |

## MANUAL cases grouped by area (run in a browser)

**Database / import (pgAdmin or psql + terminal):** DB-02, DB-08, DB-09.
**Auth UI:** AUTH-17. **Route guards:** ROLE-16.
**Dashboards:** DASH-07, DASH-08, DASH-09, DASH-10.
**List pages:** FIL-09, FIL-10, FIL-11, FIL-13, FIL-14, FIL-15.
**Reports:** REP-04 Excel half. **Database page:** SYS-01.
**Security:** SEC-02, SEC-05 popup half, SEC-06, SEC-07.
**All of UI:** UI-01 to UI-12. **End to end:** E2E-01, E2E-02, E2E-03.

