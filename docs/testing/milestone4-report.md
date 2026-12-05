# BugFlow Milestone 4: Testing, Optimization, Documentation and Deployment

Branch: milestone-4. Environment: local laptop, Django 5.2.18, PostgreSQL, React/Vite.

## Day 1: Integration testing (done)
- backend/issues/test_integration_flow.py: 4 tests (end-to-end workflow across project, issue, assignment, comment, attachment, sprint and status changes with four roles; Developer cannot create a project (403); invalid status jump rejected (400); unauthenticated requests get 401). All passed.
- Full backend suite at that point: 409 tests, OK.
- Manual UI walkthrough of the 12-step flow was not performed in full for lack of time; the API side is covered by the automated test.

## Day 2: Performance testing and optimization (done)
- Tool: management command measure_api (20 runs per endpoint, four roles, read-only), report in docs/testing/performance-baseline.md.
- Finding: GET /api/issues/ ran 15 SQL queries per request (N+1 pattern). Fix: one-line queryset change in backend/issues/views.py. Result: 3 queries per request for all roles (80% fewer). Response-time differences were within run-to-run noise, so the query count is the reliable measure. Details: docs/testing/performance-before-after.md.
- Targets met in all runs: p95 at most 500 ms and at most 20 queries per request.
- Concurrency test (200 requests, 20 workers) on the Django development server: some connection-level failures (URLError), no HTTP 5xx; cause not verified; re-run on a production-style server not performed.

## Day 3: Security testing (mostly done)
- JWT: 11 tests passed (tampered, wrong key, alg=none, expired, missing/malformed header, refresh/access misuse, deactivated user).
- Role-based access: 7 tests (issues, comments, attachments, GitHub links, Developer access to another developer's issue) and 5 tests (projects, users, sprints, backlog, role escalation) passed.
- Injection and input handling: 6 tests passed (SQL injection strings in list parameters for four roles, odd identifiers, bad bodies, pagination, unauthenticated access).
- Real finding, fixed: a Project Manager who did not manage a project could modify it (PATCH returned 200, expected 403). Fixed with an ownership check in ProjectDetailView.update.
- Real finding, fixed: JWT signing key was 9 bytes (minimum 32); replaced with a long random value kept out of git.
- Stored XSS and field validation tests (5): in progress.
- Details and limits: docs/testing/security-test-report.md.

## Day 4: Usability testing and bug fixing (pending)
## Day 5: Advanced reporting and documentation (pending)
- Coverage: 96% including test files (app-only figure to be recorded).
## Day 6: Deployment and demonstration (pending)

## Honest limits
Tests ran on a laptop with Django's test client; no penetration-testing tools, no deployed server, no external load test.
