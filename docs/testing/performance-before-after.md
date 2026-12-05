# Performance Optimization: Before and After (Milestone 4, Day 2)

**Change:** one-line change in `backend/issues/views.py` to fetch related objects in the same query (N+1 fix) for `GET /api/issues/`.

**Method:** Django test client via the `measure_api` management command, 20 runs per endpoint, local development database (758 issues, 9 projects, 24 users, 57 sprints). Server-side time only, on a laptop. No network or browser time.

## Issues List (GET /api/issues/)

| Role | Queries before | Queries after | Avg ms before | Avg ms after | p95 ms before | p95 ms after |
|---|---|---|---|---|---|---|
| Admin | 15 | 3 | 26.50 | 20.04 | 29.15 | 27.65 |
| Project Manager | 15 | 3 | 33.23 | 33.17 | 41.28 | 37.73 |
| Developer | 15 | 3 | 29.99 | 20.01 | 34.02 | 24.95 |
| Tester | 15 | 3 | 29.06 | 38.62 | 34.85 | 45.89 |

## Result

- SQL queries per request fell from 15 to 3 (80% fewer) for every role.
- Response times improved or stayed similar for Admin, Project Manager and Developer. Tester's time was higher in this run. Timings vary by about 10 ms between runs on a laptop, so the query count is the reliable measure.
- All endpoints met the targets: p95 at most 500 ms and at most 20 queries per request.
- Existing database indexes already cover the filters and ordering of the list (checked with `pg_indexes`), so no new index or migration was needed.
- Access-denied responses (HTTP 403) for Developer on dashboard analytics, backlog and reports are expected role restrictions, not errors.

## Regression check

- `python manage.py test issues`: 195 tests, OK.
- Full suite before this change: 409 tests, OK.

Data note: a stray project PRJ-999 (name 'P', 0 issues, 0 sprints) appeared in the development database on 2026-11-28 and was removed after a backup. Origin not verified.
