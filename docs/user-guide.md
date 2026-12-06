# BugFlow User Guide

BugFlow tracks software issues from report to close. Data in the demo system is a seeded sample dataset. Ask the administrator for your login.

## Roles
| Role | Can do |
|---|---|
| Admin | Everything: all projects, issues, users, reports, sprints; link GitHub commits |
| Project Manager | Works on projects they manage: issues, sprints, backlog, reports, GitHub links |
| Developer | Works on issues assigned to them; changes status along the allowed steps; adds comments |
| Tester | Verifies fixes; is offered only the status steps a tester may take |

## Logging in and out
1. Open the BugFlow address in the browser and enter your email and password.
2. "Invalid email or password" means the details are wrong. Use Logout in the sidebar when you finish. After logout, opening a protected page sends you back to the login page.

## Navigating
The sidebar shows the pages your role may use (Admin: Dashboard, Projects, Issues, Users, Reports, Database, Sprints, Backlog). Developers and Testers see their own pages (for example their assigned issues).

## Working with issues
- Issues page: search by title or ID and filter by project, type, status and priority. Admin and PM use "+ Create Issue".
- Open an issue to see the tabs Details, Comments, Attachments and Activity History.
- Add a comment on the Comments tab; add a file on the Attachments tab.
- Status follows a forward-only workflow (Open, In Progress, Testing, Resolved, Closed). Use "Move to..." and pick one of the offered steps; only the steps your role may take are offered.

## GitHub references
The Details tab shows linked commits. Admin and PM use "+ Link Commit": choose the repository, enter the commit SHA (7 to 40 hexadecimal characters) and a message. If you add a commit URL it must point to the linked repository on github.com. Developers and Testers see the links but not the button.

## Sprints and backlog
- Sprints page: filter by project and status. Admin and PM use "+ Create Sprint" (a PM only for projects they manage).
- Open a sprint to see its board; move a card with "Move to...".
- Backlog lists issues not in a sprint (Admin and PM).

## Reports and analytics (Admin and PM)
Reports and the dashboard show issue counts by status, monthly created and resolved issues, defect density, average resolution time and the bug fix rate (resolved plus closed divided by all issues). A PM sees only the projects they manage.

## Troubleshooting
| Message | Meaning and action |
|---|---|
| Invalid email or password | Check the details or ask the administrator to reset the password |
| 403 / not allowed | Your role is not allowed to do that |
| Link Commit rejected (400) | SHA must be 7 to 40 hexadecimal characters; the URL must belong to the linked repository |
| I cannot see an issue | Developers see only issues assigned to them; a PM sees only projects they manage |
| Server error (500) | Tell the administrator; check the backend log and that migrations were applied |
