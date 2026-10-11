# Phase 1.1 – Backend Skeleton

> Phase notes for the mentor evaluation. Written in plain words, based on the
> real files and commands in this repo (nothing guessed). Companion docs:
> `docs/prd.md` (what/why), `docs/architecture.md` (how), `docs/rules.md` (rules).

## 1. Goal (one sentence)

Get a Django backend that starts, reads its secrets from a `.env` file, connects
to PostgreSQL, has one working public endpoint (`/api/health/`), and defines the
custom `User` model early.

## 2. What was built (plain words + analogy)

**Analogy:** This phase is like buying an empty shop, putting in the electrical
wiring and the front door, and checking that the lights turn on — before we
bring in any furniture (the actual bug data).

Concretely we set up:

- A **Python virtual environment** (`backend/venv`) so all packages live in one
  isolated box and never touch the rest of the computer.
- A **Django project** called `config` (the "engine room" that holds settings
  and the main URL list) plus four **apps**: `accounts`, `projects`, `issues`,
  and `core`. Think of apps as departments in the shop: users, projects, issues,
  and shared tools.
- **Settings** that read secrets from `.env` (never from code) using
  `django-environ`.
- **Django REST Framework (DRF)** turned on with safe defaults: every endpoint
  requires a login by default, lists are paginated (20 per page), and search /
  filtering are wired in.
- A **public health check** at `GET /api/health/` that runs a tiny database
  query and reports `{"status":"ok","database":"connected"}`.
- The **custom `User` model**. This had to be made *now*, before any database
  tables, because Django needs to know which user model to use before it builds
  its first migration. Changing it later is painful (see rules.md §4).

## 3. How it works, step by step

```
Browser/Postman
   |  GET /api/health/
   ▼
config/urls.py            "anything starting with /api/ goes to core.urls"
   |
   ▼
core/urls.py              matches "health/" -> core/views.health_check
   |
   ▼
core/views.health_check   runs "SELECT 1" on PostgreSQL
   |
   +- DB reachable ----> {"status":"ok","database":"connected"}   (200)
   \- DB not reachable -> 500 error (so we notice the DB is down)

When Django starts, config/settings.py first reads .env via django-environ,
then loads SECRET_KEY, DB_*, DEMO_PASSWORD, CORS_ALLOWED_ORIGINS from it.
```

## 4. Files created or changed

| File | One-line purpose |
|---|---|
| `backend/requirements.txt` | Pinned list of packages (Django, DRF, SimpleJWT, psycopg, django-environ, etc.) |
| `backend/manage.py` | Django's command-line entry point (runs server, tests, migrations) |
| `backend/config/settings.py` | Reads `.env`, sets up PostgreSQL, custom user model, DRF defaults, JWT lifetimes, CORS |
| `backend/config/urls.py` | Root URL list: `/admin/` and `/api/` (delegates to `core.urls`) |
| `backend/config/wsgi.py`, `asgi.py`, `__init__.py` | Standard Django run/startup files |
| `backend/core/views.py` | The `health_check` view that pings the database and returns status JSON |
| `backend/core/urls.py` | Maps `/api/health/` to the health view |
| `backend/core/{apps,models,admin,__init__}.py`, `core/migrations/__init__.py` | Empty starter files for the `core` app |
| `backend/accounts/models.py` | The custom `User` model + `UserManager` (text id, email login, role) |
| `backend/accounts/admin.py` | Registers the custom `User` in the Django admin site |
| `backend/.env` | **Local secrets — never committed** (DB password, secret key, demo password) |
| `backend/.env.example` | A committed copy with fake values, so others know which variables exist |
| `.gitignore` (repo root) | Ignores `.env`, `venv/`, `__pycache__/`, `node_modules/`, `dist/`, etc. |

## 5. Key concepts (mini glossary for this phase)

- **Django project vs app:** the project (`config`) is the whole machine; apps
  are plug-in modules. One project, several apps.
- **Virtual environment (venv):** an isolated folder of Python packages for just
  this project. Never install packages globally.
- **`.env` file:** a plain text file of secrets that is *not* committed to Git.
  `.env.example` is the committed template with fake values.
- **`django-environ`:** a library that reads the `.env` file and turns its text
  into Python settings (e.g. `DB_PORT` becomes an integer).
- **DRF (Django REST Framework):** adds REST APIs on top of Django. `IsAuthenticated`
  means "you must be logged in" unless a view says otherwise.
- **`AUTH_USER_MODEL`:** the setting that tells Django which model is "the user".
  It must point to a model that exists *before the first migration*.
- **Health check:** a tiny public URL we can call to prove the server is up and
  the database answers.

## 6. Commands used and what each does

```powershell
cd backend
python -m venv venv                       # create the isolated package box
pip install -r requirements.txt           # install pinned packages into the venv
S:\bugflow\backend\venv\Scripts\python.exe manage.py check   # validate settings/apps, no DB writes
S:\bugflow\backend\venv\Scripts\python.exe manage.py runserver  # start the dev server on port 8000
```

> In this environment we always call the venv Python by its full path
> (`S:\bugflow\backend\venv\Scripts\python.exe`) instead of activating it.

## 7. How to verify (with the real result)

```powershell
cd s:\bugflow\backend
S:\bugflow\backend\venv\Scripts\python.exe manage.py check
```

Real output from this repo:

```
System check identified no issues (0 silenced).
```

Then, with the server running (`manage.py runserver`), open
`http://localhost:8000/api/health/` in a browser. Expected result:

```json
{"status":"ok","database":"connected"}
```

## 8. Tests added (names) and the real result

No automated tests were added in Phase 1.1. This phase was scaffolding (project,
apps, settings, health view, user model) and the checkpoint is `manage.py check`
passing plus the health URL returning the JSON above. Automated tests begin in
Phase 1.3 (the import command).

## 9. Problems hit and how they were fixed

- **Custom user model timing:** Django must know `AUTH_USER_MODEL` *before* the
  first migration is created. We therefore defined the custom `User` in Phase
  1.1 (not later), and set `AUTH_USER_MODEL = "accounts.User"` in settings.
- **Admin needs extra fields:** because our user has no `username`, the standard
  Django admin form was overridden (`add_fieldsets` / `fieldsets`) so the admin
  site works with `email`, `display_name`, and `role`.

## 10. Five likely mentor questions (short answers)

1. **Why put secrets in `.env`?** So passwords and keys never sit in the code or
   get pushed to GitHub. `.env` is git-ignored; only `.env.example` (fake values)
   is committed.
2. **What is the difference between the Django project and an app?** The project
   is the settings + wiring for the whole thing; apps are feature modules (users,
   projects, issues, shared tools).
3. **Why must `AUTH_USER_MODEL` be set before the first migration?** Migrations
   bake in the user table's shape. Switching the user model afterwards means
   rewriting migrations and data — painful and error-prone.
4. **What does `/api/health/` prove?** That the web server started *and* the
   database connection works, because it runs a real `SELECT 1` query.
5. **Why does the user log in with email, not a username?** The dataset gives us
   emails, and email is a natural unique login id, so `USERNAME_FIELD = "email"`.

## 11. What to show in the demo (screenshots to take)

- Terminal showing `manage.py check` → "System check identified no issues".
- Browser at `http://localhost:8000/api/health/` showing the status JSON.
- The `backend/` folder tree highlighting `config`, `accounts`, `projects`,
  `issues`, `core`, and the `venv`.
- `.env.example` (the fake template) — **never** the real `.env`.


