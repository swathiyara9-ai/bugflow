# Performance Baseline Report (Milestone 4, Day 2)

**Date:** 2026-11-28  
**Execution Timestamp:** 2026-11-28 22:24:31  
**Database:** PostgreSQL (`bugflow_db`)  
**Test Client:** Django REST Framework APIClient with JWT Bearer authentication  
**Requests per Endpoint:** 20 GET requests per role/endpoint  

## Data Size

- **Issues:** 758 rows
- **Projects:** 9 rows
- **Users:** 24 rows
- **Sprints:** 57 rows

## Performance Thresholds & Rules

- **Latency Flag:** p95 response time > 500 ms
- **Query Count Flag:** SQL queries per request > 20

## Top 5 Slowest Endpoints (Status 200, Ranked by p95 Latency)

| Rank | Role | Endpoint | Path | Avg (ms) | p95 (ms) | Max (ms) | SQL Queries | Flag |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | Tester | Issues List | `/api/issues/` | 38.62 | 45.89 | 46.22 | 3 | OK |
| 2 | Project Manager | Issues List | `/api/issues/` | 33.17 | 37.73 | 55.38 | 3 | OK |
| 3 | Admin | Issues List | `/api/issues/` | 20.04 | 27.65 | 42.73 | 3 | OK |
| 4 | Tester | Projects List | `/api/projects/` | 19.95 | 25.78 | 32.45 | 11 | OK |
| 5 | Developer | Issues List | `/api/issues/` | 20.01 | 24.95 | 25.34 | 3 | OK |

## Flagged Endpoints (Threshold Violations)

✅ **None.** All endpoints met the performance requirements (p95 <= 500ms and queries <= 20).

## Complete Results Table by Role

| Role | Endpoint | Path | Status | Avg (ms) | p95 (ms) | Max (ms) | SQL Queries | Status / Flags |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Admin | Dashboard Summary | `/api/dashboard/summary/` | 200 | 6.31 | 7.14 | 7.25 | 7 | OK |
| Admin | Dashboard Analytics | `/api/dashboard/analytics/?project=PRJ-001` | 200 | 7.32 | 7.88 | 8.22 | 6 | OK |
| Admin | Projects List | `/api/projects/` | 200 | 9.86 | 11.18 | 11.38 | 11 | OK |
| Admin | Project Detail | `/api/projects/PRJ-001/` | 200 | 4.11 | 5.17 | 5.18 | 3 | OK |
| Admin | Issues List | `/api/issues/` | 200 | 20.04 | 27.65 | 42.73 | 3 | OK |
| Admin | Issue Detail | `/api/issues/BUG-00757/` | 200 | 6.82 | 8.31 | 9.79 | 2 | OK |
| Admin | Sprints List | `/api/sprints/` | 200 | 6.55 | 7.64 | 9.69 | 3 | OK |
| Admin | Sprint Detail | `/api/sprints/SP-01-01/` | 200 | 8.45 | 11.54 | 15.93 | 6 | OK |
| Admin | Sprint Board | `/api/sprints/SP-01-01/board/` | 200 | 17.25 | 22.83 | 23.30 | 7 | OK |
| Admin | Backlog List | `/api/backlog/` | 200 | 15.06 | 22.26 | 25.80 | 3 | OK |
| Admin | Reports Issue Summary | `/api/reports/issue-summary/?project=PRJ-001` | 200 | 5.67 | 6.49 | 6.73 | 5 | OK |
| Project Manager | Dashboard Summary | `/api/dashboard/summary/` | 200 | 6.55 | 7.36 | 7.45 | 5 | OK |
| Project Manager | Dashboard Analytics | `/api/dashboard/analytics/?project=PRJ-001` | 200 | 7.72 | 8.14 | 9.16 | 6 | OK |
| Project Manager | Projects List | `/api/projects/` | 200 | 9.14 | 10.04 | 10.80 | 11 | OK |
| Project Manager | Project Detail | `/api/projects/PRJ-001/` | 200 | 3.51 | 3.93 | 5.00 | 3 | OK |
| Project Manager | Issues List | `/api/issues/` | 200 | 33.17 | 37.73 | 55.38 | 3 | OK |
| Project Manager | Issue Detail | `/api/issues/BUG-00757/` | 200 | 6.27 | 8.13 | 9.31 | 2 | OK |
| Project Manager | Sprints List | `/api/sprints/` | 200 | 5.85 | 6.59 | 7.19 | 3 | OK |
| Project Manager | Sprint Detail | `/api/sprints/SP-01-01/` | 200 | 7.39 | 8.09 | 8.37 | 6 | OK |
| Project Manager | Sprint Board | `/api/sprints/SP-01-01/board/` | 200 | 10.23 | 12.25 | 12.86 | 7 | OK |
| Project Manager | Backlog List | `/api/backlog/` | 200 | 11.27 | 13.30 | 14.59 | 4 | OK |
| Project Manager | Reports Issue Summary | `/api/reports/issue-summary/?project=PRJ-001` | 200 | 6.71 | 7.44 | 7.79 | 5 | OK |
| Developer | Dashboard Summary | `/api/dashboard/summary/` | 200 | 4.57 | 5.43 | 5.65 | 4 | OK |
| Developer | Dashboard Analytics | `/api/dashboard/analytics/?project=PRJ-001` | 403 | 2.00 | 2.49 | 2.86 | 1 | 403 Forbidden (Role-restricted) |
| Developer | Projects List | `/api/projects/` | 200 | 10.57 | 14.26 | 19.79 | 11 | OK |
| Developer | Project Detail | `/api/projects/PRJ-001/` | 200 | 4.22 | 7.05 | 8.13 | 3 | OK |
| Developer | Issues List | `/api/issues/` | 200 | 20.01 | 24.95 | 25.34 | 3 | OK |
| Developer | Issue Detail | `/api/issues/BUG-00756/` | 200 | 10.95 | 12.11 | 40.14 | 2 | OK |
| Developer | Sprints List | `/api/sprints/` | 200 | 5.84 | 6.75 | 6.76 | 3 | OK |
| Developer | Sprint Detail | `/api/sprints/SP-01-01/` | 200 | 8.03 | 9.44 | 9.91 | 6 | OK |
| Developer | Sprint Board | `/api/sprints/SP-01-01/board/` | 200 | 9.69 | 10.77 | 10.95 | 7 | OK |
| Developer | Backlog List | `/api/backlog/` | 403 | 1.99 | 2.72 | 3.58 | 1 | 403 Forbidden (Role-restricted) |
| Developer | Reports Issue Summary | `/api/reports/issue-summary/?project=PRJ-001` | 403 | 2.08 | 2.75 | 4.29 | 1 | 403 Forbidden (Role-restricted) |
| Tester | Dashboard Summary | `/api/dashboard/summary/` | 200 | 4.83 | 5.88 | 6.39 | 4 | OK |
| Tester | Dashboard Analytics | `/api/dashboard/analytics/?project=PRJ-001` | 403 | 3.52 | 7.24 | 11.08 | 1 | 403 Forbidden (Role-restricted) |
| Tester | Projects List | `/api/projects/` | 200 | 19.95 | 25.78 | 32.45 | 11 | OK |
| Tester | Project Detail | `/api/projects/PRJ-001/` | 200 | 13.19 | 18.17 | 18.25 | 3 | OK |
| Tester | Issues List | `/api/issues/` | 200 | 38.62 | 45.89 | 46.22 | 3 | OK |
| Tester | Issue Detail | `/api/issues/BUG-00757/` | 200 | 16.70 | 24.45 | 27.15 | 2 | OK |
| Tester | Sprints List | `/api/sprints/` | 200 | 13.12 | 17.27 | 22.56 | 3 | OK |
| Tester | Sprint Detail | `/api/sprints/SP-01-01/` | 200 | 12.55 | 18.24 | 18.59 | 6 | OK |
| Tester | Sprint Board | `/api/sprints/SP-01-01/board/` | 200 | 17.81 | 24.09 | 25.84 | 7 | OK |
| Tester | Backlog List | `/api/backlog/` | 403 | 2.49 | 3.53 | 4.25 | 1 | 403 Forbidden (Role-restricted) |
| Tester | Reports Issue Summary | `/api/reports/issue-summary/?project=PRJ-001` | 403 | 2.12 | 3.05 | 3.66 | 1 | 403 Forbidden (Role-restricted) |

## Observations & Analysis

1. **Read-Only Safety**: All requests were HTTP GET operations; no records were created, modified, or deleted during measurement.
2. **Role Scoping Efficiency**: Developer issue scoping (`_scoped_queryset`) restricts results to assigned issues with single-digit query counts.
3. **Query Optimization**: Endpoints with related foreign keys use `select_related` to avoid N+1 query patterns.
4. **Security Enforcement**: Developer and Tester requests to administrative endpoints (`/api/reports/issue-summary/` and `/api/dashboard/analytics/`) are cleanly blocked with 403 Forbidden at the permission class level.
