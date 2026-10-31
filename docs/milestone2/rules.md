# BugFlow – Milestone 2 Rules (additions to docs/rules.md)

> All rules in `docs/rules.md` (Milestone 1) still apply: one phase at a time, stop at checkpoints, explain in plain words, security, API rules, phase notes, honesty. This file adds what is specific to Milestone 2. If two files disagree, **stop and ask the owner**.

## 1. Read order before every task

1. `docs/milestone2/prd.md` (what, with the approved decisions)
2. `docs/milestone2/architecture.md` (how; only the changes)
3. `docs/milestone2/rules.md` (this file) and `docs/rules.md`
4. `docs/milestone2/phases.md` (the current phase)
5. `docs/milestone2/test-cases.md`
6. Milestone 1 docs (`docs/prd.md`, `docs/architecture.md`) for everything not changed

## 2. Branch, backup, and safe migrations

- Work on git branch `milestone-2`. Never commit to `main` or touch the `milestone-1` tag.
- **Before the first migration of Milestone 2** the owner takes a database backup (`pg_dump`). Do not run any migration against the real database until the owner confirms the backup exists.
- Migrations must be **reversible** where possible and **idempotent** when they load data. Never edit a migration that was already applied; add a new one.
- Show the migration plan (what it changes, in what order, how to roll back) in the Plan step **before** writing it.
- Test every data migration on a temporary database inside the test suite (forward, and backward if reversible) before the owner runs it on real data.
- After a migration, verify counts with SQL and report the real numbers (for example P1 26, P2 142, P3 345, P4 237; sprints 48; issues with a sprint 532).

## 3. Regression rule (very important)

- At every checkpoint run the **full** test suite (`python manage.py test`). Everything must pass.
- Milestone 1 tests may be changed **only** for deliberate Milestone 2 changes: priority values P0–P3 → P1–P4, and removal of the Testing → In Progress transition (and the tester's role in it). Each changed test is listed in the phase notes with the reason. Never weaken a test to make it pass for another reason; if an M1 test fails for an unexpected reason, **stop and tell the owner** before fixing anything.
- Update `docs/test-cases.md` (Milestone 1) where a case changes, and say so in the notes.

## 4. Activity history rules

- Every mutation that the PRD lists must write an activity row **in the same transaction** as the change (use `transaction.atomic`). No change without history, no history without a change.
- Activity is **append-only**: no update or delete endpoints, no admin edit permission.
- Messages are built on the server from real data. Never include secrets, file paths, tokens or long text bodies (for description edits just say "description edited").

## 5. File upload security rules

- Whitelist extensions (`png, jpg, jpeg, pdf, txt, log`), max 5 MB, max 10 files per issue, signature check as in the architecture file.
- Never trust the client's file name or content type. Random disk names. Original names sanitized.
- No public media route. Download only through the permission-checked endpoint with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`.
- Clean up: a failed upload leaves no file; a deleted attachment or issue removes its file after commit.
- `backend/media/` is in `.gitignore`.
- Tests must include: wrong extension, fake extension (renamed file), oversize file, 11th file, download without permission, download by a developer on an issue not assigned to them (404), and traversal-style names.

## 6. Output safety rules

- Comments, descriptions, module names, sprint names and file names are **data**. React renders them as text. Never `dangerouslySetInnerHTML`, never build HTML from them on the server.
- Validate and trim all text on the server (lengths, allowed values). Return clear field errors.

## 7. Workflow rules

- Status rules live in **one** place (`issues/services.py`). The frontend asks the server (`/transitions/`) and the board reuses `/status/`. Do not copy the rules into React again.
- Forward-only: Open → In Progress → Testing → Resolved → Closed. There is **no** reverse step.
- Error messages must follow the wording in the PRD (FR-4.1).

## 8. Sprint rules

- A sprint belongs to one project; issues can only join sprints of their own project; COMPLETED sprints are read-only; one ACTIVE sprint per project.
- PM sprint actions are limited to projects they manage; ADMIN has no limit. Enforce on the server.
- Board columns come from the server's single mapping. Do not hard-code them in the frontend.

## 9. Scope control

Do not build anything listed as out of scope in the PRD (rich text, replies, notifications, drag-and-drop, burndown, PDF export, AI features). If something seems missing, ask.

## 10. Phase notes and daily progress

- After each phase or chunk write `docs/phase-notes/m2-<number>.md` using the same 11-section format as Milestone 1 (rules.md section 13).
- The owner updates `docs/milestone2/daily-progress.md` daily (the "In my own words" answers are hers).

## 11. Cline-specific safety (also keep these lines in `.clinerules`)

- Never open or print any `.env` file. Never put secrets in code, chat or docs.
- Verify with `python manage.py test` (temporary database). Do **not** create, change or delete data in the real database, and do **not** run `migrate` on the real database unless the phase says so and the owner has confirmed the backup.
- Use `S:\bugflow\backend\venv\Scripts\python.exe` explicitly (PowerShell on Windows).
- Do not claim tests pass unless you ran them and show the real output.

## 12. Definition of done (per phase)

Tasks complete, new tests written and the **full** suite passing, checkpoint steps work, phase notes written, report delivered, owner confirmed.
