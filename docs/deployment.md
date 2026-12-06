# BugFlow Deployment Guide (production-style run on one machine)

Scope: how to run BugFlow with production settings on a single machine (waitress for the backend, the built frontend served as static files). Online hosting is not covered. HTTPS settings are not configured (see Known limits).

## 1. Requirements
- Python 3.10 (used in development), PostgreSQL, Node.js with npm.
- Backend dependencies from the backend requirements file, plus waitress.

## 2. Backend environment file (backend\.env, never committed)
| Variable | Purpose |
|---|---|
| DJANGO_SECRET_KEY | Required (no default). Long random value of at least 32 bytes: python -c "import secrets; print(secrets.token_urlsafe(64))" |
| DJANGO_DEBUG | Defaults to False when the variable is absent. The development .env sets True; set False for a deployment |
| DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT | PostgreSQL connection (no defaults) |
| JWT_ACCESS_MINUTES, JWT_REFRESH_DAYS | Token lifetimes (no defaults) |
| CORS_ALLOWED_ORIGINS | Comma-separated extra frontend origins, for example http://localhost:4173 |
| DEMO_PASSWORD | Password used by the sample-data import. settings.py has a built-in default: set your own value |
| GITHUB_REPO | Default repository for GitHub links (default swathiyara9-ai/bugflow) |

ALLOWED_HOSTS is fixed to localhost and 127.0.0.1 in backend\config\settings.py. To serve another host name, edit that line.

## 3. Install and prepare the database
    cd backend
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    pip install waitress
    python manage.py migrate

Important: migrate alone does not create the workflow states (Open, In Progress, Testing, Resolved, Closed). On an empty database, creating an issue fails with "WorkflowState matching query does not exist". The sample-data import creates them. Load it with: python manage.py import_dataset (read its options with python manage.py import_dataset --help first; do not run it on a database that already holds data unless the help says that is safe). Do not use the sample data or its demo password for real users.

## 4. Deployment checks
    python manage.py check
    python manage.py check --deploy
check --deploy lists security recommendations. At the time of writing the SECURE_* HTTPS settings are not set; record the warnings that appear.

## 5. Build the frontend
    cd frontend
    npm install
    npm run build
The API address is taken from VITE_API_URL at build time (see frontend\.env.example); without it the build uses http://localhost:8000/api. The output is in frontend\dist.

## 6. Run
Set CORS_ALLOWED_ORIGINS=http://localhost:4173 in backend\.env, then:

Terminal 1 (backend, venv active):
    cd backend
    waitress-serve --listen=127.0.0.1:8000 --threads=8 config.wsgi:application

Terminal 2 (frontend):
    cd frontend
    npm run preview -- --port 4173 --strictPort

Open http://localhost:4173 and log in. Health check: http://localhost:8000/api/health/ returns {"status": "ok", "database": "connected"}.

## 7. Backup, restore and rollback
- Backup: from backend, with the venv active:
      python manage.py dumpdata -e contenttypes -e auth.permission --indent 2 -o ..\..\bugflow_scratch\backup.json
  Keep the file outside git. A full database backup can also be taken with pg_dump (load the password from .env into PGPASSWORD for that window only; never print or commit it).
- Restore: load the backup into a migrated database with: python manage.py loaddata ..\backup.json
- Rollback: tag each release (git tag name), check out the previous tag, rebuild the frontend, restore the last backup if the data changed.

## 8. Known limits
- HTTPS settings (SECURE_SSL_REDIRECT, secure cookies, HSTS) are not set; they are needed for real hosting.
- ALLOWED_HOSTS is not configurable by environment variable.
- The sample-data import uses a default demo password unless DEMO_PASSWORD is set.
- Online hosting was not performed or tested.

## 9. Troubleshooting
| Symptom | Cause and action |
|---|---|
| ModuleNotFoundError: No module named environ | The virtual environment is not active; activate backend\venv |
| ImproperlyConfigured about a missing variable | A required variable is missing in backend\.env |
| Browser shows a CORS error | Add the exact frontend origin to CORS_ALLOWED_ORIGINS and restart the backend |
| DisallowedHost | The host name is not in ALLOWED_HOSTS |
| Everyone is logged out | The secret key changed; log in again |
| WorkflowState matching query does not exist | The workflow states are missing; run the sample-data import |
| Page loads but all requests fail | The backend is not running or VITE_API_URL points to the wrong address |

- Backup taken before the run: dumpdata of the database (about 1.3 MB), stored outside the repository.
- Backend served by waitress (waitress-serve --listen=127.0.0.1:8000 --threads=8 config.wsgi:application): "Serving on http://127.0.0.1:8000".
- CORS: a preflight request from http://localhost:4173 to /api/auth/login/ was accepted (Access-Control-Allow-Origin returned).
