# BugFlow – Milestone 1 Daily Progress

> Fill in a short entry at the end of every day and commit it. This is your visible progress for the mentor, and it forces you to explain each part in your own words (which is what the evaluation checks).
> Rule: write the "In my own words" answers yourself. Ask Claude to explain a concept if it is unclear, then close the chat and write it from memory.

## Status board

| Phase | What | Done? | Date |
|---|---|---|---|
| 0 | Prerequisites and repo | ☐ | |
| 1.1 | Backend skeleton | ☐ | |
| 1.2 | PostgreSQL and models | ☐ | |
| 1.3 | Dataset import | ☐ | |
| 2.1 | Auth API | ☐ | |
| 2.2 | Roles, permissions, user management | ☐ | |
| 2.3 | Frontend login and register | ☐ | |
| 3.1 | Issue CRUD API | ☐ | |
| 3.2 | Assignment and status workflow | ☐ | |
| 3.3 | Issue screens | ☐ | |
| 4.1 | Dashboard and reports API | ☐ | |
| 4.2 | Dashboards and navigation | ☐ | |
| 4.3 | Search, filter, pagination UI | ☐ | |
| 4.4 | Reports and Database pages | ☐ | |
| 5.1 | Full test run and fixes | ☐ | |
| 5.2 | Verify PostgreSQL data | ☐ | |
| 5.3 | README, docs, demo | ☐ | |

## Short update message for the mentor (copy, edit, send)

```
Day <N> update – BugFlow Milestone 1
Done: <phases / features finished today>
Working now: <what can be demonstrated>
Evidence: <GitHub commit link / screenshots>
Blockers: <none or the problem>
Next: <tomorrow's phases>
```

---

## Day 1 – Project Setup and Database

**Date:** ____  **Phases:** 1.1, 1.2, 1.3

**What works now:**
-

**Evidence:** (screenshots: import output, pgAdmin tables, Django admin, `/api/health/`) and commit link(s):
-

**Problems and how I fixed them:**
-

**Tests:** `python manage.py test` result: ____

**In my own words:**
1. What is a model, a migration, and a foreign key?
2. Why does the import load workflow states, users, and projects before issues?
3. What does "idempotent" mean and why does our import need it?
4. Why do we keep the dataset's text IDs (like `BUG-00001`) as primary keys?
5. What does `/api/health/` prove?

**Tomorrow:** Day 2 phases (2.1 to 2.3)

---

## Day 2 – Login and Role Management

**Date:** ____  **Phases:** 2.1, 2.2, 2.3

**What works now:**
-

**Evidence:** (register page, login page, "Login Successful", Postman 403 for a Developer) and commit link(s):
-

**Problems and how I fixed them:**
-

**Tests:** `python manage.py test` result: ____

**In my own words:**
1. What is the difference between authentication and authorization?
2. What is inside a JWT and how does the server trust it?
3. Why are passwords hashed, and what would go wrong if they were not?
4. Why can't a user choose their own role when registering?
5. What is the difference between a 401 and a 403?

**Tomorrow:** Day 3 phases (3.1 to 3.3)

---

## Day 3 – Issue Management

**Date:** ____  **Phases:** 3.1, 3.2, 3.3

**What works now:**
-

**Evidence:** (create form, issue list, edit, assign modal, status update, delete modal, Postman collection) and commit link(s):
-

**Problems and how I fixed them:**
-

**Tests:** `python manage.py test` result: ____

**In my own words:**
1. What is CRUD? Which API call does each letter use?
2. What does a serializer do?
3. Why is there one function (`can_change_status`) for all status changes?
4. Why does a Developer get 404 (not 403) for an issue assigned to someone else?
5. Walk through the allowed status transitions and say who may do each one.

**Tomorrow:** Day 4 phases (4.1 to 4.4)

---

## Day 4 – Dashboard and UI

**Date:** ____  **Phases:** 4.1, 4.2, 4.3, 4.4

**What works now:**
-

**Evidence:** (all four role dashboards, filtered issue list, Reports, Database page) and commit link(s):
-

**Problems and how I fixed them:**
-

**Tests:** `python manage.py test` result: ____

**In my own words:**
1. How does each role's dashboard get different numbers from the same API?
2. Why do we count with database queries instead of looping in Python?
3. What does pagination do and why does the list show 20 rows per page?
4. Why do we keep filters in the URL?
5. Why does the Database page never show the password?

**Tomorrow:** Day 5 phases (5.1 to 5.3)

---

## Day 5 – Testing, Fixes and Demo

**Date:** ____  **Phases:** 5.1, 5.2, 5.3

**What works now:**
-

**Evidence:** (test results, README, screenshots folder) and commit link(s):
-

**Test results:** automated: ____ passed / ____ total. Manual cases (`test-cases.md`): ____ pass / ____ fail.

**Bugs found and fixed (details in the Bug Log):**
-

**In my own words:**
1. Walk through the whole BugFlow workflow, Report → Prioritize → Assign → Fix → Test → Close → Analyze, and say which part of the app does each step.
2. How did you prove the data is really stored in PostgreSQL?
3. What are the known limitations of Milestone 1?
4. How does this project differ from the PDF (stack, ports, priority labels), and why?
5. What will Milestone 2 add?

---

## Weekly summary (for the mentor review)

- **Delivered vs the PDF's Milestone 1 deliverables:** (list)
- **Total commits:** ____
- **Test coverage:** automated ____ / manual ____
- **Known issues:** (list)
- **Lessons learned:** (3 bullet points)
