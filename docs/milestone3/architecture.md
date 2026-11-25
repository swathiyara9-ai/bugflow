# BugFlow – Milestone 3 Architecture

Builds on M1/M2 architecture. No new major libraries.

New/changed components
- backend/issues/: performance tuning, transitions endpoint, reporting queries reuse analytics.py
- backend/analytics/: new module for defect density, resolution time, trend series
- frontend/pages/AdminDashboard.jsx: pie (status), bar (severity), line (monthly trends)
- frontend/components/Charts.jsx: add LineChart
- .github/workflows/: CI workflow for tests
- docs/postman/: M3 collections

API additions
- GET /api/issues/{id}/transitions/
- GET /api/reports/issue-summary/ (already exists, extend)
- GET /api/analytics/defect-density, /api/analytics/resolution-time, /api/analytics/trends

Database
- Reuse existing schema. Analytics queries use DB aggregation only.

Security
- Same JWT auth, role scoping. No public media.

Front-end
- Reuse existing AuthContext/ProtectedRoute. Use server-driven transitions only.