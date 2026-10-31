# BugFlow – Milestone 2 Test Cases

> Run these after each chunk and fully on Day 5. For each case write what really happened in **Actual** and set **Status** to Pass or Fail. Automated results go in `docs/milestone2/test-results.md`; this file is the full checklist the mentor can follow.
> Milestone 1 cases (`docs/test-cases.md`) still apply as **regression** (section J). Where Milestone 2 changes behavior, the M1 case is updated and noted.

## Setup and baseline (fresh, untouched dataset after the Milestone 2 migrations)

- Accounts: Admin, PM (`jordan.lee@example.org`), Developer (`riley.chen@example.org`), Tester (`emerson.clark@example.org`). Password = your `DEMO_PASSWORD`.
- Priorities: **P1 26, P2 142, P3 345, P4 237** (750 issues).
- Sprints: **48** (all COMPLETED, 6 per project). Issues with a sprint: **532**; without: **218**.
- Backlog (no sprint, not Resolved/Closed): **87** (Open 26, In Progress 43, Testing 18).
- Activity: **750** backfilled `CREATED` rows.
- Legend: 400 invalid input or invalid transition, 401 not logged in, 403 not allowed, 404 not found or not visible.

---

## A. Classification and prioritization (Day 1)

| ID | Test case | Steps | Expected | Actual | Status |
|---|---|---|---|---|---|
| CLS-01 | Priority conversion counts | Count by priority in PostgreSQL | P1 26, P2 142, P3 345, P4 237; no P0 | | |
| CLS-02 | Conversion is reversible | Run the migration test (automated) | Forward then backward gives the original counts | | |
| CLS-03 | Priority validation | POST an issue with priority `P0` and `P5` | 400 for both | | |
| CLS-04 | Create with all fields | Tester creates an issue with type, severity, priority, environment, business impact, module | 201; every value saved and shown on details | | |
| CLS-05 | Module required | Create without a module | 400 / field error; nothing saved | | |
| CLS-06 | Module suggestions | Pick a project in the form | Suggestions are that project's modules; a new module can be typed | | |
| CLS-07 | Type options | Open the Type dropdown | Bug, Feature Request, Enhancement, Technical Debt, Support Ticket | | |
| CLS-08 | Severity options | Open the Severity dropdown | Critical, High, Medium, Low | | |
| CLS-09 | Priority options | Open the Priority dropdown | P1 Fix immediately, P2 Fix soon, P3 Fix when possible, P4 Low priority | | |
| CLS-10 | Environment and business impact | Dropdowns | Environment: Development, QA, Staging, Production; impact: Critical, High, Medium, Low; optional | | |
| CLS-11 | Issue list columns | Open Issues | Columns ID, Title, Type, Severity, Priority, Module, Status, Assigned To, Created, Actions with colored badges | | |
| CLS-12 | Priority badge | Hover a P1 badge | Tooltip "Fix immediately"; details page shows "P1 - Fix immediately (Critical)" | | |
| CLS-13 | Priority filter | Filter P1 | 26 issues | | |
| CLS-14 | Severity and module filters | Filter severity = Critical; type a module | Lists narrow correctly; combined with other filters; URL keeps them; Clear resets | | |
| CLS-15 | Edit classification | Edit severity and priority, save | Saved; `updated_date` today; an UPDATED activity row exists | | |
| CLS-16 | No old values | Look through list, dashboards, reports | No "P0" anywhere | | |
| CLS-17 | Support Ticket kept | Filter type = Support Ticket | 29 issues | | |

## B. Comments (Day 2)

| ID | Test case | Steps | Expected | Actual | Status |
|---|---|---|---|---|---|
| CMT-01 | Add a comment | Post a comment on an issue | Saved; shows author, role and timestamp; tab count +1 | | |
| CMT-02 | No data loss | Reload the page; log in as another role and open the issue | The comment is still there with the same text | | |
| CMT-03 | Empty comment | Submit empty / spaces only | 400 / button disabled; nothing saved | | |
| CMT-04 | Too long | 2001 characters | 400 with a message | | |
| CMT-05 | Order and time | Post two comments | Oldest first; timestamps in local time | | |
| CMT-06 | Edit own | Edit your comment | Saved; shows "edited" | | |
| CMT-07 | Edit someone else's | Try as another user (API) | 403; no Edit button in the UI | | |
| CMT-08 | Delete own | Delete your comment | Removed; activity row COMMENT_DELETED | | |
| CMT-09 | PM/Admin delete any | PM deletes a tester's comment | Removed | | |
| CMT-10 | Developer visibility | Developer comments on an assigned issue; opens one not assigned | Comment works; other issue is 404 | | |
| CMT-11 | Closed issue | Comment on a Closed issue | Allowed | | |
| CMT-12 | Plain text | Post `<script>alert(1)</script> **bold**` | Shown as plain text; no popup; no formatting | | |
| CMT-13 | Line breaks | Post two lines | Both lines shown | | |

## C. Attachments (Day 2)

| ID | Test case | Steps | Expected | Actual | Status |
|---|---|---|---|---|---|
| ATT-01 | Upload png | Upload a small png with a description | Listed with name, size, uploader, date, description | | |
| ATT-02 | Upload pdf, jpg, txt, log | Upload one of each | All accepted | | |
| ATT-03 | Download | Click Download | The file saved is identical (same size and content) | | |
| ATT-04 | Wrong type | Upload `.exe`, `.html`, `.svg` | 400 with a clear message | | |
| ATT-05 | Fake extension | Rename an `.exe` to `.png` and upload | 400 (content does not match) | | |
| ATT-06 | Too big | Upload a file over 5 MB | Rejected with a clear message | | |
| ATT-07 | Count limit | Upload the 11th file to one issue | 400 | | |
| ATT-08 | Odd names | Upload a file named `..\..\x.png` or with strange characters | Stored safely; shown with a cleaned name; nothing written outside `backend/media` | | |
| ATT-09 | Delete | Uploader deletes; PM deletes another's | Row removed and file gone from `backend/media` | | |
| ATT-10 | Delete not allowed | Tester deletes another user's file | 403 | | |
| ATT-11 | Download permission | Developer requests a file of an issue not assigned to them | 404 | | |
| ATT-12 | Not public | Try opening a path under `/media/...` in the browser | Not found; there is no public route | | |
| ATT-13 | Headers | Inspect the download response | `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, whitelisted content type | | |
| ATT-14 | No orphans | Force a failed upload (invalid file) | No row and no file left | | |
| ATT-15 | Issue deleted | Delete an issue that has attachments | Files removed from disk; rows gone | | |
| ATT-16 | Activity | Upload and delete | ATTACHMENT_ADDED and ATTACHMENT_REMOVED rows | | |

## D. Activity history (Day 2 and 4)

| ID | Test case | Steps | Expected | Actual | Status |
|---|---|---|---|---|---|
| ACT-01 | Backfill | Count `CREATED` rows | 750 | | |
| ACT-02 | New issue | Create an issue | One CREATED row with the creator | | |
| ACT-03 | Edit | Change severity and priority | One UPDATED row naming the fields with old → new | | |
| ACT-04 | No change | Save the edit form with no changes | No new row | | |
| ACT-05 | Assign / unassign | Assign, then unassign | ASSIGNED (with name) and UNASSIGNED rows | | |
| ACT-06 | Status change | Move through statuses | One STATUS_CHANGED row per change with old, new, actor, time | | |
| ACT-07 | Rejected change | Try an invalid transition | **No** activity row is created | | |
| ACT-08 | Comment / attachment | Add and delete both | Matching rows | | |
| ACT-09 | Sprint | Add to and remove from a sprint | SPRINT_ADDED and SPRINT_REMOVED rows | | |
| ACT-10 | Order | Open the Activity tab | Newest first, with actor and timestamp; "Load more" works | | |
| ACT-11 | Append-only | Try PATCH/DELETE on an activity row (API) | 405 / 403; admin site read-only | | |
| ACT-12 | Same transaction | Automated rollback test | A failed change leaves no activity row | | |
| ACT-13 | Visibility | Developer opens the activity of an unassigned issue | 404 | | |

## E. Sprints (Day 3)

| ID | Test case | Steps | Expected | Actual | Status |
|---|---|---|---|---|---|
| SPR-01 | Imported sprints | Count sprints and statuses | 48, all COMPLETED | | |
| SPR-02 | Issue links | Count issues with a sprint | 532; each issue's sprint belongs to its project | | |
| SPR-03 | Create sprint (Admin) | Name, goal, start and end date, project | 201; status PLANNED; ID like `SP-03-07` | | |
| SPR-04 | Dates | End before start | 400 | | |
| SPR-05 | Duplicate name | Same name in the same project | 400; allowed in another project | | |
| SPR-06 | PM limits | PM creates a sprint for a project they do not manage | 403; allowed for managed projects | | |
| SPR-07 | Roles | Developer or Tester tries to create | 403; no button | | |
| SPR-08 | Start | Start a PLANNED sprint | ACTIVE | | |
| SPR-09 | One active | Start a second sprint in the same project | 400 | | |
| SPR-10 | Edit | Edit a PLANNED sprint; try a COMPLETED one | First works; second 400 | | |
| SPR-11 | Delete | Delete an empty PLANNED sprint; one with issues | First works; second 400 | | |
| SPR-12 | Complete | Complete an ACTIVE sprint | COMPLETED; unfinished issues back in the backlog; SPRINT_REMOVED rows | | |
| SPR-13 | Completed is read-only | Add an issue to a COMPLETED sprint | 400 | | |
| SPR-14 | Sprint list | Filter by project and status | Correct lists, paginated | | |

## F. Backlog and sprint board (Day 3)

| ID | Test case | Steps | Expected | Actual | Status |
|---|---|---|---|---|---|
| BKL-01 | Backlog size | Admin opens Backlog (all projects) | 87 issues; none Resolved or Closed; none with a sprint | | |
| BKL-02 | Backlog search | Search a title word or ID | Narrowed list | | |
| BKL-03 | PM scope | PM opens Backlog | Only projects they manage | | |
| BKL-04 | Access | Developer or Tester opens `/backlog` | Not allowed page / 403 | | |
| BKL-05 | Assign to sprint | Tick 3 issues, choose a PLANNED sprint of the same project | 3 added; backlog −3; SPRINT_ADDED rows | | |
| BKL-06 | Wrong project | Force an issue of another project (API) | 400 | | |
| BKL-07 | Resolved issue | Try to add a Resolved or Closed issue (API) | 400 | | |
| BKL-08 | Remove from sprint | Remove an issue | Back in the backlog | | |
| BRD-01 | Columns | Open a sprint board | To Do, In Progress, Done with counts | | |
| BRD-02 | Mapping | Check cards | Open → To Do; In Progress and Testing → In Progress; Resolved and Closed → Done | | |
| BRD-03 | Summary | Compare summary and columns | Total = sum; Completed = Done; In Progress; Remaining = To Do | | |
| BRD-04 | Card status change | Developer moves own card to the next status | Card moves; summary updates; STATUS_CHANGED row | | |
| BRD-05 | Invalid change | Try an invalid move on a card (API) | 400, board unchanged | | |
| BRD-06 | Developer scope | Developer opens a board | Only own cards | | |
| BRD-07 | Completed board | Open a COMPLETED sprint | Read-only, no controls | | |

## G. Workflow validation (Day 4)

| ID | Test case | Who | Expected | Actual | Status |
|---|---|---|---|---|---|
| WFL-01 | Open → In Progress | Developer (own) | 200 | | |
| WFL-02 | In Progress → Testing | Developer (own) | 200 | | |
| WFL-03 | Testing → Resolved | Tester | 200 | | |
| WFL-04 | Resolved → Closed | PM or Admin | 200 | | |
| WFL-05 | Open → Testing (skip) | Admin | 400, message names the next allowed status | | |
| WFL-06 | Open → Resolved, Open → Closed | Admin | 400 | | |
| WFL-07 | Testing → In Progress | Tester and Admin | 400 "Invalid transition..." (the reverse step is removed) | | |
| WFL-08 | Resolved → In Progress, Resolved → Open | Admin | 400 | | |
| WFL-09 | Closed → anything | Admin | 400, "no next status" | | |
| WFL-10 | Same status | Admin | 400 | | |
| WFL-11 | Unknown status | Admin | 400 | | |
| WFL-12 | Developer on Testing → Resolved | Developer | 403 with the role message | | |
| WFL-13 | Tester on Open → In Progress | Tester | 403 | | |
| WFL-14 | Developer, issue not assigned | Developer | 404 | | |
| WFL-15 | Check order | Tester: Open → Resolved | 400 (invalid transition is checked before role) | | |
| WFL-16 | Transitions endpoint | Each role on each status | Matches the rules; empty when none | | |
| WFL-17 | UI success box | Allowed change | Green "Status updated successfully!"; stepper moves | | |
| WFL-18 | UI invalid box | Choose a "not allowed" status and click Update | Red "Invalid Transition" box with the server's message; status unchanged | | |
| WFL-19 | Stepper | Open details for each status | Current status highlighted, earlier ones marked done | | |
| WFL-20 | Full matrix | Automated test | Every role × every status pair behaves as specified | | |

## H. Automation (Day 3 and 4)

| ID | Test case | Steps | Expected | Actual | Status |
|---|---|---|---|---|---|
| AUT-01 | Resolved dates | Move an issue to Resolved | `resolved_date` = today; `resolution_time_hours` = days since created × 24 | | |
| AUT-02 | Closed unchanged | Close the issue | Those fields unchanged | | |
| AUT-03 | Sprint completion | Complete a sprint with unfinished issues | They return to the backlog automatically; Done issues stay; logged | | |
| AUT-04 | Everything logged | After a full lifecycle | History shows every step with actor and time | | |
| AUT-05 | Atomic | Automated rollback test | A failure in automation leaves status unchanged | | |

## I. Security (Milestone 2 additions)

| ID | Test case | Expected | Actual | Status |
|---|---|---|---|---|
| SEC-M2-01 | Script in comment / sprint name / module / file name | Shown as text; no popup | | |
| SEC-M2-02 | Direct file URL guess | No public route; download needs login and permission | | |
| SEC-M2-03 | Upload content spoofing | Rejected by the signature check | | |
| SEC-M2-04 | Developer on other issues via comments/attachments/activity/board | 404 everywhere | | |
| SEC-M2-05 | PM on sprints of unmanaged projects | 403 everywhere | | |
| SEC-M2-06 | History tampering via API | Not possible | | |
| SEC-M2-07 | No secrets | No password, token or file path in any response or log | | |

## J. Regression and integration (Day 5)

| ID | Test case | Expected | Actual | Status |
|---|---|---|---|---|
| REG-01 | Full automated suite | `python manage.py test` all OK (Milestone 1 tests included) | | |
| REG-02 | List of changed M1 tests | Only priority P1–P4 and the removed reverse step; each one documented | | |
| REG-03 | Login, register, roles | Work as before (M1 AUTH and ROLE cases) | | |
| REG-04 | Issue CRUD and assignment | Work as before | | |
| REG-05 | Dashboards | Each role's numbers match the database; no P0 | | |
| REG-06 | Search, filters, pagination | Work as before plus the new filters | | |
| REG-07 | Reports and CSV export | Work; totals match the dashboard | | |
| REG-08 | Database page | Works; no secrets | | |
| REG-09 | Fresh setup | A fresh database: migrate, import_dataset gives 20/8/5/750, 48 sprints, P1–P4 counts, 750 CREATED rows | | |
| INT-01 | Classification ↔ board | New issue's badges appear on the board card | | |
| INT-02 | Comments ↔ activity | Every comment appears in both tabs and counts match | | |
| INT-03 | Sprint ↔ workflow | Status changes made on the board show in the issue details and its activity | | |
| INT-04 | Dashboard consistency | After the demo flow, dashboard counts match the database | | |

## K. End-to-end demo (the mentor flow)

| ID | Step | Expected | Actual | Status |
|---|---|---|---|---|
| E2E-M2-01 | Tester creates an issue with type, severity, P1, environment, module | Saved and visible in the list | | |
| E2E-M2-02 | Tester comments and uploads a screenshot | Both visible; counts updated | | |
| E2E-M2-03 | PM creates and starts a sprint; assigns the issue from the backlog; assigns a developer | Issue on the board in To Do | | |
| E2E-M2-04 | Developer tries Open → Testing | Red Invalid Transition box | | |
| E2E-M2-05 | Developer: In Progress, comment, Testing | Card moves; comment saved | | |
| E2E-M2-06 | Tester: Resolved | resolved date and hours set | | |
| E2E-M2-07 | PM: Closed; card in Done | Summary shows it completed | | |
| E2E-M2-08 | Activity History | Whole story in order, no rejected move | | |
| E2E-M2-09 | pgAdmin | Issue, comment, attachment and activity rows exist | | |
| E2E-M2-10 | Complete the sprint | Any unfinished issues return to the backlog | | |

---

## Results summary (fill in on Day 5)

| Section | Cases | Passed | Failed | Notes |
|---|---|---|---|---|
| A Classification | 17 | | | |
| B Comments | 13 | | | |
| C Attachments | 16 | | | |
| D Activity | 13 | | | |
| E Sprints | 14 | | | |
| F Backlog and board | 15 | | | |
| G Workflow | 20 | | | |
| H Automation | 5 | | | |
| I Security | 7 | | | |
| J Regression and integration | 13 | | | |
| K End to end | 10 | | | |
| **Total** | **143** | | | |

## Bug log

| # | Case | What went wrong | Cause | Fix | Re-test |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
