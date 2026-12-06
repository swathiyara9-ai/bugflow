# BugFlow Milestone 4: Testing, Optimization, Documentation and Deployment

Branch: milestone-4. Environment: local laptop (Windows, Chrome), Django 5.2.18, PostgreSQL, React/Vite. Data: seeded synthetic dataset (758 issues in 8 projects).

## Summary of verified results
| Item | Result |
|---|---|
| Full backend suite (python manage.py test, from the backend folder, virtual environment active) | 453 tests, all passed (OK), 634 s |
| App-only code coverage (tests, migrations, security tests and scripts excluded) | 94% (2096 statements, 136 missed); measured before the fix-rate endpoint was added |
| Real findings found by testing and fixed | 3 (project edit by another PM, short JWT signing key, GitHub link validation) |
| Issues List SQL queries per request | 15 -> 3 (all roles) |

## Day 1: Integration testing (done)
- backend/issues/test_integration_flow.py, 4 tests, all passed: end-to-end workflow with four roles (project, issue, assignment, comment, attachment, sprint, status changes); Developer cannot create a project (403); invalid status jump rejected (400); unauthenticated requests get 401.
- The 12-step manual UI test planned for Day 1 was not performed in full for lack of time; the Day 4 walkthrough covers the main UI paths.

## Day 2: Performance testing and optimization (done)
- Tool: management command measure_api (20 runs per endpoint, four roles, read-only GET). Reports: docs/testing/performance-baseline.md and performance-before-after.md.
- Finding: GET /api/issues/ ran 15 SQL queries per request (N+1 pattern). Fix: one-line queryset change in backend/issues/views.py. Result: 3 queries per request for every role (80% fewer). Response-time differences were within run-to-run noise, so the query count is the reliable measure. All endpoints met p95 <= 500 ms and <= 20 queries.
- Concurrency test (200 requests, 20 workers, read-only) on the Django development server: some connection-level failures (URLError), no HTTP 5xx; the cause was not verified and the re-run on a production-style server was not performed.
- Cline reported that existing database indexes cover the list filters; this was not independently verified.

## Day 3: Security testing (done)
| Area | Tests | Result |
|---|---|---|
| JWT (tampered, wrong key, alg=none, expired, missing/malformed header, refresh/access misuse, deactivated user) | 11 | Passed |
| Role access: issues, comments, attachments, GitHub links, other developer's issue | 7 | Passed |
| Role access: projects, users (role escalation), sprints, backlog | 5 | Passed after fix 1 |
| SQL injection strings, odd identifiers, bad bodies, pagination | 6 | Passed |
| Stored XSS strings and field validation (issues, sprints) | 5 | Passed |
| GitHub link validation (SHA format, repository, commit URL) | 5 | Passed after fix 3 |

Findings (all fixed and retested):
1. A Project Manager who did not manage a project could modify it (PATCH returned 200, expected 403). Cause: role was checked but not ownership. Fix: ownership check in ProjectDetailView.update.
2. JWT signing key was 9 bytes (minimum 32). Replaced with a long random value kept out of git.
3. The GitHub link endpoint accepted any text as a commit SHA and any http/https URL as a commit link. Fix: SHA must be 7 to 40 hexadecimal characters; a supplied commit URL must start with https://github.com/<linked repository>/commit/. One older Milestone 3 test used a non-matching URL and its test data was corrected.
Other checks: no tokens or private keys in git; .env not tracked; no dangerouslySetInnerHTML or innerHTML in the frontend (the only match is a comment); the only raw SQL is the constant SELECT 1 in /api/health/; DEBUG read from the environment (default False); ALLOWED_HOSTS limited; CORS limited to the local React origin; PBKDF2 default hasher. Details: docs/testing/security-test-report.md.

## Day 4: Usability testing (done)
- Manual walkthrough as the four roles: 9 of 9 checks passed (sidebar pages load; add a comment; GitHub References shows; PM creates a sprint on a managed project and moves a board card; Developer sees only own issues and the Link Commit button is hidden; Tester is offered only Testing -> Resolved; logout and protected URL redirect to login). Details: docs/testing/usability-test-report.md. Limits: one tester, local machine, no external users.

## Day 5: Advanced reporting and documentation (done)
Figures below come from the seeded synthetic dataset and say nothing about real team performance.
| Metric | Value | Source |
|---|---|---|
| Issues | 758 (open 113, in progress 134, testing 69, resolved 137, closed 305) | /api/analytics/status-breakdown/ |
| Bug fix rate = (resolved + closed) / total | 58.3% overall; 52.6% (PRJ-002) to 64.4% (PRJ-008) per project | /api/analytics/fix-rate/ (new, 5 tests) |
| Average resolution time | 6.87 days overall; 0.6 days (PRJ-008) to 19.8 days (PRJ-005) per project | /api/analytics/resolution-time/ |
| Monthly created and resolved | 12-month window | /api/analytics/trends/ |
| Defect density | per project and per module | /api/analytics/defect-density/ |
- resolved_per_month adds up to 126 while resolution-time counts 442 resolved or closed issues: the trends endpoint uses a 12-month window and the resolution-time endpoint counts all resolved or closed issues.
- Documents: docs/api/api-reference.md and docs/api/routes.txt, docs/user-guide.md, docs/deployment.md (all written). The Postman collection update was not done.

## Day 6: Production-style run (done) and demonstration
- python manage.py check: no issues. python manage.py check --deploy: 4 warnings, all HTTPS-related (SECURE_HSTS_SECONDS, SECURE_SSL_REDIRECT, SESSION_COOKIE_SECURE, CSRF_COOKIE_SECURE); no DEBUG or secret-key warning.
- Frontend build succeeded (918 modules; main bundle 710.58 kB, 202.14 kB gzipped; Vite size warning only). Backend served by waitress, frontend by vite preview at http://localhost:4173. Backup taken first. Details: docs/deployment.md.
- Final demonstration and presentation: to be done by the team.

## Skipped or not verified (recorded honestly)
- Day 1 manual 12-step UI test (replaced by the 9-check Day 4 walkthrough).
- Concurrency re-run on a production-style server; cause of the dev-server connection failures not verified.
- Reports, analytics and dashboard role scoping rely on the Milestone 3 tests (part of the full suite), not on new tests.
- No dependency vulnerability scan, no penetration-testing tools, no deployed server, no online hosting.
- HTTPS hardening settings (SECURE_SSL_REDIRECT, secure cookies, HSTS) are not set; they belong to real hosting.

- Postman collection not updated for the endpoints added in Milestones 3 and 4 (the Markdown API reference is current).
- Coverage (94%) was measured before the fix-rate endpoint was added and was not re-measured.
- Concurrency test not re-run on waitress; online hosting not performed.
