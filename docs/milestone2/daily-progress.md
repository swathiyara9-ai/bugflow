# BugFlow – Milestone 2 Daily Progress

> Fill in a short entry at the end of every day and commit it. The "In my own words" answers must be yours: if something is unclear, ask Claude to explain it, then write the answer from memory.

## Status board

| Chunk | What | Done? | Date |
|---|---|---|---|
| M2-0 | Tag M1, branch, backup, docs | ☐ | |
| M2.1 | Backend: priority P1-P4, affected module, filters | ☐ | |
| M2.2 | Frontend: forms, list, badges, filters | ☐ | |
| M2.3 | Backend: comments, attachments, activity | ☐ | |
| M2.4 | Frontend: issue details tabs | ☐ | |
| M2.5 | Backend: sprints, backlog, board | ☐ | |
| M2.6 | Frontend: sprints, backlog, board | ☐ | |
| M2.7 | Backend: forward-only workflow, automation | ☐ | |
| M2.8 | Frontend: status panel, stepper | ☐ | |
| M2.9 | Optional: dashboard extras | ☐ | |
| M2.10 | Coverage audit and regression | ☐ | |
| M2.11 | Documentation | ☐ | |

## Update message for the mentor (copy, edit, send)

```
Day <N> update – BugFlow Milestone 2
Done: <chunks / features finished today>
Working now: <what can be demonstrated>
Evidence: <GitHub commit link / screenshots>
Blockers: <none or the problem>
Next: <tomorrow's chunks>
```

---

## Day 1 – Classification and prioritization

**Date:** ____  **Chunks:** M2.1, M2.2

**What works now:**
-

**Evidence** (priority counts in psql, create form, issue list with new columns, filters) and commits:
-

**Problems and fixes:**
-

**Tests:** `python manage.py test` result: ____

**In my own words:**
1. What is the difference between severity and priority? Give an example of a high-severity, low-priority issue.
2. What is a data migration, and why did we make the priority one reversible and take a backup first?
3. What is the "affected module" and where is it stored?
4. Why do the P0–P3 values in the dataset become P1–P4?
5. Why did we change some Milestone 1 tests, and which ones?

---

## Day 2 – Comments, attachments, activity history

**Date:** ____  **Chunks:** M2.3, M2.4

**What works now:**
-

**Evidence** (comments, upload and download, rejected files, activity timeline, backfill count) and commits:
-

**Problems and fixes:**
-

**Tests:** ____

**In my own words:**
1. Why is the activity history written in the same transaction as the change?
2. Why is history append-only?
3. Why are attachments downloaded through the API instead of a public link?
4. How do we stop a renamed `.exe` from being uploaded as a `.png`?
5. Why are comments shown as plain text and never as HTML?

---

## Day 3 – Sprints and backlog

**Date:** ____  **Chunks:** M2.5, M2.6

**What works now:**
-

**Evidence** (sprint list, create sprint, backlog, assign to sprint, board, complete sprint) and commits:
-

**Problems and fixes:**
-

**Tests:** ____

**In my own words:**
1. What is a backlog and how do we define it in BugFlow?
2. What is a sprint, and why does each sprint belong to a project?
3. How are the five statuses shown in the three board columns?
4. What happens to unfinished issues when a sprint is completed, and why?
5. Why did we create the Sprint table and load the data before turning the text column into a foreign key?

---

## Day 4 – Workflow automation and lifecycle validation

**Date:** ____  **Chunks:** M2.7, M2.8

**What works now:**
-

**Evidence** (valid and invalid transitions, red and green boxes, stepper, activity entries) and commits:
-

**Problems and fixes:**
-

**Tests:** ____

**In my own words:**
1. What is an issue lifecycle, and what are the allowed transitions now?
2. Why did we remove Testing → In Progress?
3. What is the difference between a 400 and a 403 in the status endpoint, and which is checked first?
4. What does "workflow automation" mean here? Name the automatic actions.
5. Why does the frontend ask the server which transitions are allowed instead of keeping its own rules?

---

## Day 5 – Integration, testing and demo

**Date:** ____  **Chunks:** M2.10, M2.11

**What works now:**
-

**Evidence** (test results, README, demo recording, screenshots) and commits:
-

**Test results:** automated ____ passed / ____ total. Manual cases (`test-cases.md`): ____ pass / ____ fail.

**Bugs found and fixed (details in the bug log):**
-

**In my own words:**
1. What is the difference between integration testing, functional testing, validation testing and regression testing? Give one example of each from BugFlow.
2. How did you prove that Milestone 1 still works?
3. Walk through one issue from creation to closure, naming what was recorded at each step.
4. What are the known limitations of Milestone 2?
5. What will Milestone 3 probably add?

---

## Weekly summary (for the mentor review)

- **Delivered vs the mentor's Milestone 2 list:** (classification, comments and attachments, activity history, sprints and backlog, workflow validation and automation, integration)
- **Total commits:** ____
- **Tests:** automated ____ / manual ____
- **Known issues:** (list)
- **Lessons learned:** (3 bullet points)
