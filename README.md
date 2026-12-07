# BugFlow

BugFlow is a software issue tracking and resolution platform. Teams report issues, classify and prioritize them, assign them, discuss them, plan sprints, move issues through a validated workflow, and analyze the results, all in one place.

It was built as a Python Full Stack internship project. All data in the demo is synthetic.

## Features

- **Four roles** (Admin, Project Manager, Developer, Tester) with JWT authentication and role-based access enforced on the server
- **Issue management**: create, edit, delete, assign, and track issues with type, severity, priority (P1 to P4), affected module, and environment
- **Collaboration**: plain-text comments, file attachments (png, jpg, pdf, txt, log; up to 5 MB), and an append-only activity history
- **Agile planning**: backlog, sprints, and a sprint board (To Do, In Progress, Done)
- **Validated workflow**: Open, In Progress, Testing, Resolved, Closed. Only forward moves are allowed, and each move is checked against the user's role. Automatic actions set the resolved date and resolution time
- **Dashboards and reports**: a dashboard per role, issue reports with CSV export, and analytics (defect density, resolution time, status breakdown, trends, fix rate)
- **GitHub commit linking**: attach commits to issues, with validation of the commit hash and URL
- **Tested**: 453 backend tests, including integration, security (JWT, role access, injection, XSS and validation), and performance checks

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React (Vite), React Router, axios, recharts |
| Backend | Django 5.2, Django REST Framework, SimpleJWT |
| Database | PostgreSQL |
| Quality | Django test framework, coverage, GitHub Actions |
| Run (production-style) | waitress, built frontend |

## How an issue moves

```
Report -> Prioritize -> Assign -> Fix -> Test -> Close -> Analyze

Open -> In Progress -> Testing -> Resolved -> Closed   (forward only)
```

| Role | Can do |
|---|---|
| Admin | Manage users, see everything, reports, system status |
| Project Manager | Manage projects, sprints and backlog for managed projects, assign issues, close issues |
| Developer | Work on assigned issues (Open to In Progress to Testing), comment, attach files, link commits |
| Tester | Report issues, verify fixes (Testing to Resolved), comment, attach files |

The API checks the workflow and the role on every request: an invalid move returns 400, a move the role may not make returns 403, and issues a Developer cannot see return 404.

## Getting started

### Prerequisites

- Python 3.10 or newer
- Node.js 18 or newer
- PostgreSQL 14 or newer
- Git

### 1. Clone

```bash
git clone https://github.com/swathiyara9-ai/bugflow.git
cd bugflow
```

### 2. Database

Create an empty PostgreSQL database:

```bash
psql -U postgres -c "CREATE DATABASE bugflow_db;"
```

### 3. Backend

Windows PowerShell:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

macOS or Linux:

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `backend/.env` and fill in your own values (database password, a long random `DJANGO_SECRET_KEY`, and a demo password for the sample users). Generate a secret key with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Never commit the `.env` file.

Create the tables and load the sample data:

```bash
python manage.py migrate
python manage.py import_dataset
python manage.py runserver
```

The import creates sample users, projects, workflow states, sprints, and about 750 issues from the CSV files in `backend/data/`. It prints one sample login per role. Every imported user gets the value of `DEMO_PASSWORD` from your `.env` as their password.

Sample accounts: `alex.morgan@example.org` (Admin), `jordan.lee@example.org` (Project Manager), `riley.chen@example.org` (Developer), `emerson.clark@example.org` (Tester).

The API runs at http://localhost:8000/api/ and a health check is at http://localhost:8000/api/health/.

### 4. Frontend

In a second terminal:

```bash
cd frontend
npm install
cp .env.example .env      # Windows: Copy-Item .env.example .env
npm run dev
```

Open http://localhost:5173 and log in with a sample account.

## Tests

From the `backend` folder with the virtual environment active:

```bash
python manage.py test
```

The full suite takes several minutes. To run one part, name the module, for example `python manage.py test issues` or `python manage.py test security`.

To measure code coverage:

```bash
coverage run manage.py test
coverage report
```

## Documentation

- `docs/api/api-reference.md`: API reference
- `docs/user-guide.md`: how each role uses the application
- `docs/deployment.md`: production-style run (debug off, waitress, built frontend, backup and restore)
- `docs/testing/`: integration, performance, security, and usability test reports

## Project structure

```
bugflow/
  backend/
    config/          Django settings and URLs
    accounts/        users, roles, login
    projects/        projects
    issues/          issues, workflow, dashboards, analytics, reports
    sprints/         sprints, backlog, board
    collaboration/   comments, attachments, activity history
    githublink/      GitHub commit links
    core/            permissions, dataset import, health check
    security/        security tests
    data/            sample CSV files (synthetic)
  frontend/          React application (Vite)
  docs/              documentation and test reports
```

## Security notes

- Passwords are hashed with Django's default hasher; secrets and database credentials are read from environment variables.
- JWT access and refresh tokens, with tampered, expired, and wrongly signed tokens rejected.
- Role checks and ownership checks run in the API, not only in the interface.
- Comments, names, and descriptions are returned and displayed as plain text.
- Uploads are checked for type, size, and file content, and are downloaded only through a permission-checked API route.
- For a real deployment, also enable the HTTPS-only settings (secure cookies, HSTS, SSL redirect) and set `ALLOWED_HOSTS` for your domain.

## Limitations

- Run locally; not hosted online.
- Resolution time has day-level precision because issues store dates, not times.
- Comments are plain text; no notifications and no drag-and-drop on the sprint board.
- The sample data is synthetic, so analytics figures show that the features work and do not describe real team performance.

## License

Released under the MIT License. See [LICENSE](LICENSE).
