# BugFlow – Milestone 3 Rules

All M1 and M2 rules still apply.

1. One chunk at a time, stop at checkpoints, run full test suite each time.
2. Never run migrate on real DB unless backup confirmed and phase requires it.
3. Performance: APIs must be ≤300 ms p95. Use DB aggregation, select_related, indexes.
4. Analytics queries must be DB-only (no Python loops over 750 rows).
5. Charts must be server-driven data; no client-side duplication of business rules.
6. GitHub integration: manual linking only for now; no webhook secrets stored in code.
7. CI workflow runs tests only; no secrets committed.
8. Phase notes: docs/phase-notes/m3-<n>.md with the 11 sections.