# Security Test Report (Milestone 4, Day 3)

## Method and limits
- Automated tests (Django APITestCase) run with python manage.py test against a throw-away test database. The real database was not used.
- Environment: local laptop, Django 5.2.18, PostgreSQL, Django test client. No penetration-testing tools and no deployed server were tested.
- Expected results come from the project rules (docs/rules.md, milestone rules), not from the behaviour of the code.

## Results
| Area | Tests | Result |
|---|---|---|
| JWT: tampered payload, wrong signing key, alg=none, expired token, missing header, malformed header, refresh token as access token, access token at refresh endpoint, deactivated user login, deactivated user's existing token, valid token | 11 | Passed |
| Role-based access: issues (list, retrieve, create, update, assign, status change, delete), comments, attachments, GitHub links, unauthenticated 401, access to another developer's issue | 7 | Passed |
| Role-based access: projects, users (including role/is_staff escalation), sprints, backlog | 5 | Passed after the fix below |
| Injection and input handling (SQL injection strings in search/filter/order/sort parameters, odd identifiers, bad bodies, pagination) | 6 | Passed |
| Stored XSS strings and field validation (issues, sprints) | 5 | Passed |
| Full backend suite at that point | 432 | All passed (OK) |

## Findings
1. Broken object-level authorization on projects (fixed). A Project Manager who did not manage a project could modify it: PATCH /api/projects/PRJ-001/ by another PM returned 200 (expected 403) and the description changed. Cause: the view checked the user's role but not ownership of the project. Fix: ownership check in ProjectDetailView.update (Admin may change any project, a PM only projects they manage). Retest: the RBAC module passes (5 tests) and the projects app tests pass (11 tests).
2. Short JWT signing key. The JWT library warned that the signing key was 9 bytes (minimum 32). The key was replaced with a long random value stored in the environment file, which is not committed. Verification: the InsecureKeyLength warning no longer appears when the JWT tests run (checked).
3. Low risk observation: /api/health/ is open to anyone and returns only status and database connectivity (it runs a constant SELECT 1 and no user input).

## Mistakes in the tests themselves (not application bugs)
- First JWT run: 3 of 11 failed because of test mistakes (an invalid way of building an expired token, a wrong expected status for an access token sent to the refresh endpoint, and a missing Authorization header in the valid-token test). The tests were corrected.
- First XSS/validation run: failed because the issue payload omitted the required module field. The payload was corrected.

## Other checks
- Secrets: no GitHub tokens or private keys found in the repository (git grep); the environment file is not tracked by git.
- Raw SQL: the only raw query is the constant SELECT 1 in the health check; everything else uses the Django ORM, which parameterizes values.
- Frontend: no use of dangerouslySetInnerHTML, innerHTML or eval in frontend/src; the only match is a comment in CommentsTab.jsx stating that comments are rendered as plain text.
- Configuration: DEBUG is read from the environment and defaults to False; ALLOWED_HOSTS is limited to localhost and 127.0.0.1; CORS allows only the local React origin plus an environment list (never *); password validators are configured; Django's default PBKDF2 hasher is used.

## Not done / future work
- HTTPS hardening settings (SECURE_SSL_REDIRECT, secure cookies, HSTS) are not set and belong to deployment.
- ALLOWED_HOSTS and CORS must be set to the real host and frontend origin on deployment.
- No dependency vulnerability scan (pip-audit) and no external penetration test were run.
- Reports, analytics and dashboard role scoping rely on the Milestone 3 tests, which are part of the full suite; they were not re-tested separately here.


## Addendum: GitHub link validation (Milestone 4, Day 3)
- Tests: security.tests.test_github_link_validation (5 tests).
- Finding (fixed): the link endpoint accepted any text of up to 40 characters as a commit SHA and any http or https URL as a commit link (9 sub-cases returned 201 instead of 400 before the fix, e.g. a URL on another host, localhost, a look-alike host github.com.evil.com, another repository). file:// and javascript: URLs were already rejected by Django's URLField.
- Fix: the SHA must be 7 to 40 hexadecimal characters and a supplied commit URL must start with https://github.com/<linked repository>/commit/. Retest: the new tests and the existing githublink tests pass (38 tests).
- Note: no explicit rule for these two cases existed in the docs, so the tests apply the secure default and are named with the suffix _secure_default.

## Addendum: GitHub link validation (Milestone 4, Day 3)
- Tests: security.tests.test_github_link_validation (5 tests).
- Finding (fixed): the link endpoint accepted any text of up to 40 characters as a commit SHA and any http or https URL as a commit link (9 sub-cases returned 201 instead of 400 before the fix, e.g. a URL on another host, localhost, a look-alike host github.com.evil.com, another repository). file:// and javascript: URLs were already rejected by Django's URLField.
- Fix: the SHA must be 7 to 40 hexadecimal characters and a supplied commit URL must start with https://github.com/<linked repository>/commit/. Retest: the new tests and the existing githublink tests pass (38 tests).
- Note: no explicit rule for these two cases existed in the docs, so the tests apply the secure default and are named with the suffix _secure_default.
