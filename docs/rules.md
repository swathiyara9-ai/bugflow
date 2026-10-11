# BugFlow – Development Rules (read before every task)

> These rules apply to every change made in this repository by Antigravity or anyone else.
> The owner (Swathi) is a student who must **understand and explain** every part in a mentor evaluation. Build in small, explainable steps.

---

## 1. Source of truth

Read in this order before starting any phase:

1. `docs/prd.md` – what to build and why
2. `docs/architecture.md` – how it is built (stack, tables, APIs, folders)
3. `docs/rules.md` – this file
4. `docs/phases.md` – the current phase, tasks, and checkpoint
5. `docs/test-cases.md` – what must pass (created after phases.md)

If two files disagree, or something is unclear, **stop and ask the owner**. Do not guess.

## 2. Work incrementally (most important rule)

- Do **one phase at a time**, exactly as written in `phases.md`.
- At the end of a phase, **stop at the checkpoint**. Do not start the next phase until the owner confirms.
- Make small, targeted changes. No refactoring or "improvements" outside the current phase.
- No feature creep. If it is not in `prd.md` for Milestone 1, do not build it (sprints, comments, attachments, AI/ML, resolution suggestions, Docker, CI, integrations are all **out of scope**).

## 3. Explain while building

After every phase, reply with this report:

1. **What was built** – in plain, easy words (as if explaining to a first-year student)
2. **Why** – how it fits the BugFlow workflow
3. **Files created or changed** – with a one-line purpose each
4. **Commands to run** – copy-paste ready, in order
5. **How to verify** – exact steps and the expected result
6. **Assumptions or deviations** – anything not exactly as the docs say
7. **Open questions** – anything the owner must decide

Never claim a test passed or a feature works unless it was actually run. Show the real output.

## 4. Stack and conventions

- **Backend:** Python 3.11+, Django, Django REST Framework, SimpleJWT, django-filter, django-cors-headers, `psycopg[binary]`, django-environ. **Frontend:** React (Vite), React Router, axios, recharts (only for charts).
- Do not add other major libraries without asking. Pin versions in `requirements.txt` / `package.json`.
- Always use a virtual environment (`venv`). Never install packages globally.
- Django apps: `accounts`, `projects`, `issues`, `core` (see `architecture.md`).
- **Set `AUTH_USER_MODEL` to the custom user before the first migration.** Changing it later is painful.
- Keep functions short and readable. Add comments that explain **why**, not just what.
- Business rules live in one place each. Example: a single function `can_change_status(user, issue, new_status)` decides every status change; views call it and never duplicate the rules.
- Use serializers for validation. Use `select_related` on list endpoints to avoid slow queries.
- Naming: `snake_case` for Python, `PascalCase` for React components, `camelCase` for JS variables.

## 5. Security rules

- Secrets (DB password, `DJANGO_SECRET_KEY`, `DEMO_PASSWORD`) live **only** in `.env`. `.env` is in `.gitignore`. Commit `.env.example` with fake values.
- Passwords are stored hashed (Django's `set_password` / default hasher). Never log, print, return, or display a password or a token.
- API responses must never include password hashes.
- **The server is the real security.** Every protected endpoint checks authentication AND role in the backend. Hiding a menu in React is not security.
- Self-registration always creates a `TESTER`. A client must never be able to choose its own role.
- The "Login Successful" screen shows "Token: Generated (JWT)" as text. It never displays the token.
- The Database page and `system/status/` never expose the DB password or any secret.
- Set CORS to the frontend origin only (`http://localhost:5173`), not `*`.

## 6. Data rules (the dataset)

- The dataset is **synthetic**. Say so in the README and documentation. Never present it as real incident data.
- Keep the dataset's text IDs (`USR-001`, `PRJ-001`, `ST-01`, `BUG-00001`) as primary keys.
- Open CSVs with `encoding="utf-8-sig"` (they have a BOM). Blank cell = `NULL`.
- Do not edit the original CSV files. Fix or convert values in the import code.
- The import is **idempotent**: running it twice must not duplicate rows. Counts after import: 20 users, 8 projects, 5 workflow states, 750 issues. Status counts: Open 114, In Progress 135, Testing 66, Resolved 134, Closed 301.
- Trust the `environment` column, not the environment mentioned in a description.
- Do not import `sprints.csv` or `resolution_suggestions.csv` in this milestone.

## 7. API rules

- All endpoints under `/api/`. Everything is protected except `auth/register/`, `auth/login/`, `auth/refresh/`, and `health/`.
- Status codes: 200/201 success, 400 validation or invalid status transition, 401 not logged in, 403 role not allowed, 404 not found.
- Error body: `{"detail": "human readable message"}` or serializer field errors.
- Lists are paginated (page size 20). Filters and search are done on the server.
- A DEVELOPER's issue queryset is always filtered to their assigned issues, in every endpoint.
- New issues start as `Open`; the issue ID is generated on the server (next `BUG-xxxxx` number, safe against duplicates).

## 8. Frontend rules

- All HTTP calls go through one API client that attaches the JWT. No scattered `fetch` calls.
- Every page handles **loading**, **error**, and **empty** states.
- Menus come from the role (see `prd.md` section 7). Route guards redirect unauthorized users, but the API still enforces rules.
- Match the PDF screenshots in layout and fields (see `prd.md` section 12), but do not spend time on pixel-perfect polish.
- Use real data from the API. No hard-coded fake data in finished screens.

## 9. Testing rules

- Every phase that adds backend behavior adds automated tests (Django `APITestCase`).
- Run `python manage.py test` before declaring a checkpoint done. All tests must pass.
- Test the sad paths too: wrong password (401), wrong role (403), invalid transition (400), missing field (400).
- Keep the front-end check manual (browser walkthrough) and record it in `docs/test-cases.md`.
- When a bug is found, write a test that reproduces it, fix it, and confirm the test passes.

## 10. Git and daily progress

- The owner must show visible progress each day. Make **one or more small commits per phase** with clear messages: `Day 2 / Phase 2.1: add JWT login and register`.
- `.gitignore` must include `.env`, `venv/`, `__pycache__/`, `node_modules/`, `*.pyc`, `dist/`.
- Never commit secrets or a real `.env`.
- At the end of each day, update `docs/daily-progress.md` (what was done, evidence such as screenshots, what is next).

## 11. Honesty in documentation

- Document only what is actually implemented and tested.
- Known deviations from the PDF must be listed in the README: Python/Django instead of Spring Boot; Django on port 8000 instead of Spring Boot on 8080; priorities stored as P0–P3 and shown with labels; text IDs; comments in the Assign modal omitted.
- Do not list technologies the owner has not actually used in this project.

## 12. Definition of done (per phase)

A phase is done only when: the tasks in `phases.md` are complete, tests for the phase pass, the checkpoint steps work, the report in section 3 has been delivered, and the owner has confirmed.

## 13. Phase notes

After every phase (or chunk of phases), create `docs/phase-notes/phase-<number>.md`. It must be written for a student who has to explain this work to a mentor. Use plain, easy words and ONLY describe what was actually done in this repo (check the real files and test output; never guess). Sections:

1. Goal in one sentence.
2. What was built, in plain words, with a simple real-life analogy.
3. How it works step by step (a small text diagram of the flow).
4. Files created or changed, each with a one-line purpose.
5. Key concepts explained simply (a mini glossary for this phase).
6. Commands used and what each one does.
7. How to verify, with the real results.
8. Tests added (names) and the real result.
9. Problems hit and how they were fixed.
10. Five likely mentor questions with short answers.
11. What to show in the demo (screenshots to take).

