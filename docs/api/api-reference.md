# BugFlow API Reference

Base path: /api/. Format: JSON. Source of the route list: Django URL resolver (docs/api/routes.txt).

## Authentication
- Log in with POST /api/auth/login/ (body: email, password). The response contains an access token and a refresh token (JWT).
- Send the access token in every protected request: Authorization: Bearer <access token>.
- A refresh token cannot be used as an access token, and an access token cannot be used at the refresh endpoint (covered by JWT tests).
- Status codes: 401 missing or invalid token, 403 role not allowed, 400 validation error, 404 not found.

## Endpoints

### Health, system and authentication
| Route | Methods | Purpose |
|---|---|---|
| /api/health/ | GET | Health check (database connectivity). Open to anyone |
| /api/system/status/ | GET | System and database status card. Admin only |
| /api/auth/register/ | POST | Create an account |
| /api/auth/login/ | POST | Log in, returns tokens |
| /api/auth/refresh/ | POST | Get a new access token from a refresh token |
| /api/auth/me/ | GET, PATCH | Current user profile |
| /api/auth/change-password/ | POST | Change own password |

### Users
| Route | Methods | Purpose |
|---|---|---|
| /api/users/ | GET, POST | List and create users |
| /api/users/<user_id>/ | GET, PUT, PATCH, DELETE | Read, update, deactivate or delete a user |

### Projects
| Route | Methods | Purpose |
|---|---|---|
| /api/projects/ | GET, POST | List and create projects (create body: project_name, description, created_date, project_manager, lifecycle_status) |
| /api/projects/<project_id>/ | GET, PUT, PATCH | Read and update a project |

### Issues
| Route | Methods | Purpose |
|---|---|---|
| /api/issues/ | GET, POST | List and create issues (create body: title, description, issue_type, severity, priority, project, module) |
| /api/issues/<issue_id>/ | GET, PUT, PATCH, DELETE | Read, update or delete an issue |
| /api/issues/modules/ | GET | List modules |
| /api/issues/<issue_id>/assign/ | POST | Assign an issue (body: assigned_to) |
| /api/issues/<issue_id>/status/ | POST | Change status (forward-only workflow) |
| /api/issues/<issue_id>/transitions/ | GET | Allowed next statuses for the current user |
| /api/issues/<issue_id>/activity/ | GET | Activity history |
| /api/workflow-states/ | GET | List workflow states |

### Comments and attachments
| Route | Methods | Purpose |
|---|---|---|
| /api/issues/<issue_id>/comments/ | GET, POST | List and add comments |
| /api/issues/<issue_id>/comments/<comment_id>/ | PATCH, DELETE | Edit or delete a comment |
| /api/issues/<issue_id>/attachments/ | GET, POST | List and upload attachments |
| /api/issues/<issue_id>/attachments/<attachment_id>/ | DELETE | Delete an attachment |
| /api/issues/<issue_id>/attachments/<attachment_id>/download/ | GET | Download an attachment |

### Sprints and backlog
| Route | Methods | Purpose |
|---|---|---|
| /api/sprints/ | GET, POST | List and create sprints (create body: project, sprint_name, goal, start_date, end_date) |
| /api/sprints/<sprint_id>/ | GET, PATCH, DELETE | Read, update or delete a sprint |
| /api/sprints/<sprint_id>/start/ | POST | Start a sprint |
| /api/sprints/<sprint_id>/complete/ | POST | Complete a sprint |
| /api/sprints/<sprint_id>/board/ | GET | Sprint board |
| /api/sprints/<sprint_id>/assign-issues/ | POST | Add issues to a sprint |
| /api/sprints/<sprint_id>/remove-issues/ | POST | Remove issues from a sprint |
| /api/backlog/ | GET | Backlog |

### Dashboard, reports and analytics
| Route | Methods | Purpose |
|---|---|---|
| /api/dashboard/summary/ | GET | Role-based dashboard summary |
| /api/dashboard/analytics/ | GET | Dashboard analytics |
| /api/reports/issue-summary/ | GET | Project-wise issue summary |
| /api/reports/issue-summary/export/ | GET | Export of the issue summary |
| /api/analytics/defect-density/ | GET | Defect density |
| /api/analytics/resolution-time/ | GET | Resolution time |
| /api/analytics/status-breakdown/ | GET | Status breakdown |
| /api/analytics/trends/ | GET | Trends |
| /api/analytics/fix-rate/ | GET | Bug fix rate: (resolved + closed) / total, overall and per project. ADMIN and PM only |

### GitHub links
| Route | Methods | Purpose |
|---|---|---|
| /api/github/repos/ | GET | Connected repositories visible to the user |
| /api/github/link/ | POST | Link a commit to an issue |
| /api/github/links/<link_id>/ | DELETE | Delete a linked commit |
| /api/issues/<issue_id>/github/ | GET | Linked commits of an issue |

## Role rules verified by tests or measurements
- Issue delete: Admin and Project Manager 204; Developer and Tester 403; anonymous 401.
- Project update (PUT, PATCH): Admin may change any project; a Project Manager only a project they manage (fixed in Milestone 4, test added).
- Developers see only issues assigned to them and cannot access another developer's issue, its comments, attachments or GitHub links.
- Developer gets 403 on dashboard analytics, backlog and the issue-summary report (measured in the performance run).
- Users cannot change their own role or is_staff flag.
- Link and delete GitHub commits: Admin and Project Manager only (Project Manager only on projects they manage).
- /api/system/status/: Admin only.

## Not documented here
Response bodies and every request field are not listed; see the serializers, the Postman collection in docs/postman and the test files for working examples.

