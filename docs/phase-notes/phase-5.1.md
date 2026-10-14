# Phase 5.1 – Test coverage audit (backend)

## 1) Goal in one sentence
Map every case in test-cases.md to a real automated test, add the missing ones, and record honest results.

## 2) What was built, in plain words, with a simple real-life analogy
A full stock-check of the test suite: each of the 141 case IDs now has a row saying COVERED (with the exact test name), PARTIAL, or MANUAL, 13 brand-new API tests fill the gaps that could be automated, and docs/test-results.md records the real green run. Like checking every item on a packing list before a trip — ticking what is in the bag, adding what fits, and honestly listing what must be bought at the destination (the browser).

## 3) How it works step by step (a small text diagram of the flow)
```
test-cases.md (141 IDs) -> search backend/*/tests.py for each behaviour
  -> COVERED: name exact test method(s) / PARTIAL: note the gap / MANUAL: browser or real DB only
  -> 13 new APITestCase tests for automatable gaps (no app code changed)
  -> manage.py test (temporary DB) -> 167 tests, OK
  -> docs/test-results.md (real output + full table) + MANUAL checklist for the owner
```

## 4) Files created or changed, each with a one-line purpose
- `backend/core/tests.py` – added `HealthCheckTests` (DB-01/SYS-05).
- `backend/accounts/tests.py` – added `AuthAuditTests` (AUTH-12, SEC-01 users/me half).
- `backend/issues/tests.py` – fixture split into `IssueTestFixture` mixin + `IssueAPITests`; added `IssueAuditTests` (ISS-08/18, ROLE-09 tester, SEC-01/04/05) and `IssueWorkflowAuditTests` (STAT-13/14/16/17).
- `docs/test-results.md` (new) – real output + per-case table + MANUAL groups.
- `docs/phase-notes/phase-5.1.md` (new) – this file.

## 5) Key concepts explained simply (a mini glossary for this phase)
- **Coverage audit:** matching each requirement to the test that proves it.
- **PARTIAL vs MANUAL:** PARTIAL = an automated test proves half (e.g. API stores a script title, but "no popup" needs eyes); MANUAL = only a browser or the real database can prove it.
- **Temporary database:** `manage.py test` builds and destroys `test_bugflow_db`; real data is never touched.

## 6) Commands used and what each one does
- `manage.py test core.tests.HealthCheckTests accounts.tests.AuthAuditTests issues.tests.IssueAuditTests issues.tests.IssueWorkflowAuditTests` – ran the 13 new tests first (OK).
- `S:\bugflow\backend\venv\Scripts\python.exe manage.py test` – full suite on the temporary DB (real output below).
- `git status --short` equivalent (file listing) – confirmed only tests + docs changed.

## 7) How to verify, with the real results
- Full suite real output: `Ran 167 tests in 379.497s` – `OK` (baseline before: 154 tests OK; +13 new, zero failures).
- No test failed, so per the task instructions no bug-fix stop was needed (no app code changed at all).

## 8) Tests added (names) and the real result
- `HealthCheckTests.test_health_without_token_200` (DB-01/SYS-05).
- `AuthAuditTests.test_login_empty_fields_rejected_without_tokens` (AUTH-12) and `test_user_list_and_me_never_expose_password` (SEC-01).
- `IssueAuditTests`: `test_create_ignores_client_sent_status_and_starts_open` (ISS-08), `test_delete_missing_issue_404` (ISS-18), `test_tester_assign_gets_403` (ROLE-09), `test_issue_detail_never_exposes_password` (SEC-01), `test_search_with_sql_injection_text_is_safe` (SEC-04), `test_script_in_title_is_stored_as_plain_text` (SEC-05 API half).
- `IssueWorkflowAuditTests`: `test_admin_resolved_to_closed_ok` (STAT-13), `test_developer_and_tester_cannot_close_issues` (STAT-14), `test_open_to_closed_400` (STAT-16), `test_closed_to_open_400` (STAT-17).
- All 13 pass; full 167 pass.

## 9) Problems hit and how they were fixed
- Subclassing `IssueAPITests` for the audit classes re-ran all 47 parent tests inside each subclass (107 tests for 13 new). Fixed by extracting the fixture into `IssueTestFixture` (no TestCase base) and mixing it into each class.
- The moved `_set_status`/`_status` helpers were briefly unreachable from the audit class (AttributeError on 4 tests). Fixed by moving them into the shared fixture.
- AUTH-12 wording vs reality: test-cases.md says "400 / form validation" but the API returns 401 for empty credentials (authenticate() cannot distinguish them); the test asserts 401 + no tokens and documents that 400 is the frontend form's job. No app change made.

## 10) Five likely mentor questions with short answers
1. "How many tests pass?" – 167, OK, on the temporary database (real output in test-results.md).
2. "What was missing?" – 13 small API tests (health, empty login, status-on-create, tester-assign-403, close-permissions, injection/script safety, password leaks).
3. "Why are some cases still manual?" – They need eyes (menus, charts, modals, popups) or the real 750-row database (pgAdmin counts, 38-page pagination).
4. "Did you change app code to make tests pass?" – No: tests only. Nothing failed, so no fix was needed.
5. "What should I run in the browser?" – The MANUAL list at the end of test-results.md, grouped by area (DB, dashboards, list pages, reports, UI-01–12, E2E-01–03).

## 11) What to show in the demo (screenshots to take)
The `Ran 167 tests / OK` terminal output, docs/test-results.md open on the coverage table, and one MANUAL browser check per area (e.g. Admin menu, filtered list, Reports CSV in Excel, Database banner).
