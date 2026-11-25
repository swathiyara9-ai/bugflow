# BugFlow – Enterprise Bug Tracking & Agile Management System

[![CI](https://github.com/swathiyara9-ai/bugflow/actions/workflows/ci.yml/badge.svg)](https://github.com/swathiyara9-ai/bugflow/actions/workflows/ci.yml)

> **Notice:** The seed dataset included in this repository is strictly **synthetic** and designed for educational, demonstration, and evaluation purposes. It does not represent real incident, user, or production vulnerability data.

---

## Overview

BugFlow is a full-stack, enterprise-grade bug tracking and agile project management application. It enables engineering teams, QA analysts, and project managers to report, triage, assign, track, and resolve software defects within structured workflow pipelines.

### Key Capabilities
- **Role-Based Access Control (RBAC)**: Fine-grained permissions across four distinct roles (`ADMIN`, `PROJECT_MANAGER`, `DEVELOPER`, `TESTER`).
- **Defect Lifecycle & Workflow**: State transition engine (Open, In Progress, Testing, Resolved, Closed) with transition guards.
- **Sprint Management & Scrum Board**: Sprint planning, backlog prioritization, and interactive status boards.
- **Project Analytics & Quality Monitoring**: Database-aggregated metrics for defect density, resolution time, and 12-month defect trends.
- **Admin Dashboard**: Visual defect summaries featuring status distribution, severity breakdowns, and monthly defect trends.
- **GitHub Integration**: Direct linking of bug tickets to GitHub commits on [`swathiyara9-ai/bugflow`](https://github.com/swathiyara9-ai/bugflow) with clickable commit URLs and role-scoped commit deletion.
- **Collaboration**: Threaded comments with edit/delete boundaries, file attachments, and comprehensive activity history auditing.

---

## Tech Stack

- **Backend**: Python 3.10+, Django 5.2, Django REST Framework, SimpleJWT (JWT Authentication), django-filter, django-cors-headers, `psycopg` (PostgreSQL 15+).
- **Frontend**: React 18, Vite, React Router 6, Axios, Recharts.
- **CI/CD & DevOps**: GitHub Actions CI with automated PostgreSQL service container testing and production build verification.

---

## Known Deviations from Reference Architecture

As documented in project development guidelines, the following deliberate architectural choices differ from the initial reference PDF:
1. **Python / Django Framework**: Built with Python/Django and Django REST Framework rather than Java / Spring Boot.
2. **Server Port**: Backend REST API operates on port `8000` (instead of `8080`).
3. **Priority Taxonomy**: Priorities are recorded internally as `P0`–`P3` and displayed in the UI with human-friendly labels (Critical, High, Medium, Low).
4. **Primary Key Architecture**: Text primary keys (`USR-001`, `PRJ-001`, `ST-01`, `BUG-00001`, `SPR-001`) are preserved directly from the synthetic dataset.
5. **Assignment Modal**: Inline comments during ticket reassignment were omitted in favor of dedicated, audited issue comments.

---

## Quickstart & Local Setup

### Prerequisites
- Python 3.10+
- Node.js 20+ (Node 24 recommended)
- PostgreSQL 14+ running locally on port 5432

### Backend Setup
1. Create and activate a virtual environment:
   ```bash
   cd backend
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure environment variables:
   Copy `.env.example` to `.env` in the `backend/` folder and populate your PostgreSQL credentials.
4. Apply database migrations:
   ```bash
   python manage.py migrate
   ```
5. Import synthetic seed data:
   ```bash
   python manage.py import_dataset
   ```
6. Start the development server:
   ```bash
   python manage.py runserver 8000
   ```

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
4. Access the application in your browser at `http://localhost:5173`.

---

## Automated Testing & CI

### Running Backend Tests
Execute the full test suite from the `backend/` directory:
```bash
cd backend
python manage.py test
```

### Running Frontend Production Build
Validate the React build from the `frontend/` directory:
```bash
cd frontend
npm run build
```

### Continuous Integration (CI)
GitHub Actions automatically runs on all pushes and pull requests to `main` and `milestone-*` branches:
- **Backend Job**: Spins up a PostgreSQL 15 container on Ubuntu, installs cached Python dependencies, executes the test suite, and validates that at least 200 tests run and pass.
- **Frontend Job**: Installs dependencies via `npm ci` and verifies that the production bundle compiles with zero errors.
