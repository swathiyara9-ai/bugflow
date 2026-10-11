# Phase 2.2 – Role Permissions & User Management

> Phase notes for the mentor evaluation. Plain words, based on the real files
> and real command output in this repo.

## 1. Goal (one sentence)

Make the server enforce who can do what (roles), and add the admin-only Users
API to list, create, edit, and deactivate/delete users.

## 2. What was built (plain words + analogy)

**Analogy:** A permission class is a security guard at a door. Before the view
(the room behind the door) runs, the guard checks the person's role badge. Wrong
role → turned away with **403** (forbidden). No badge at all → **401** (not
logged in). The guard is on the *server*, so even if someone hides the button in
the app, the API still says no.

We added:

- `core/permissions.py` with four guards: `IsAdmin`, `IsAdminOrPM`,
  `IsDeveloper`, `IsTester`.
- A **Users API** (admin-only): list, create, view, edit, and delete users.
- One **PM exception**: a Project Manager may fetch the **developer list**
  (`GET /api/users/?role=DEVELOPER`) to fill the "Assign To" dropdown later.
- **Role changes are admin-only.** Only an ADMIN may change a role.
- **Safe delete:** if a user has any issues, `DELETE` **deactivates** them
  instead of deleting, so history is not lost.

## 3. How it works, step by step

```
GET /api/users/                (Bearer token)
   |
   ▼
IsAuthenticated guard ----- no token -----> 401
   |
   ▼
IsAdminOrPM guard --------- not admin/PM -> 403
   |
   ▼
role == PROJECT_MANAGER?
   |-- yes -- and ?role != DEVELOPER --> 403 (PM may only list developers)
   |-- no ----------------------------> list users (admin sees anyone)

POST /api/users/               (Bearer token)
   |
   ▼
IsAuthenticated + IsAdmin ---- not admin ----> 403
   |
   ▼
AdminUserCreateSerializer (admin MAY set the role; password is hashed) -> 201

PATCH /api/users/<id>/         (Bearer token)
   |
   ▼
IsAdmin ---- not admin ----> 403   |   admin --> update fields (role included)

DELETE /api/users/<id>/
   |
   ▼
user has issues? -- yes --> deactivate (is_active=False), 200
                   -- no --> delete the row, 204
```

## 4. Files created or changed

| File | One-line purpose |
|---|---|
| `backend/core/permissions.py` | The role guard classes (IsAdmin, IsAdminOrPM, IsDeveloper, IsTester) |
| `backend/accounts/serializers.py` | Added admin create/update serializers (admin may set role; password hashed) |
| `backend/accounts/views.py` | Added the Users API (list/create/detail: get, patch, delete) |
| `backend/accounts/urls.py` | Added `/api/users/` and `/api/users/<user_id>/` routes |

## 5. Key concepts (mini glossary for this phase)

- **Permission class:** a gate that runs before a view and allows/blocks by role.
- **401 vs 403:** 401 = "I don't know who you are" (no/invalid token); 403 = "I
  know who you are, but you're not allowed" (wrong role).
- **Role matrix (prd.md section 5):** the table of which role may do which action.
- **Deactivate vs delete:** deactivate flips `is_active` to False (can't log in,
  but the row and its history stay); delete removes the row.
- **Admin-only role change:** only an ADMIN may change a user's role — a safety
  rule so nobody can promote themselves.

## 6. Commands used and what each does

```powershell
cd s:\bugflow\backend
S:\bugflow\backend\venv\Scripts\python.exe manage.py check    # validate wiring
S:\bugflow\backend\venv\Scripts\python.exe manage.py test     # run all tests
```

## 7. How to verify (with the real result)

Live smoke test (as a logged-in Developer and with no token):

```
== users list as DEVELOPER (expect 403) ==
status: 403 body: {"detail":"You do not have permission to perform this action."}

== users list with NO token (expect 401) ==
status: 401
```

Full test suite (`manage.py test`):

```
Found 45 test(s).
System check identified no issues (0 silenced).
Ran 45 tests in 79.400s

OK
```

## 8. Tests added (names) and the real result

New tests in `backend/accounts/tests.py` (class `UserManagementTests`):

| Test name | What it checks |
|---|---|
| `test_users_list_admin_ok` | Admin can list users (200) |
| `test_users_list_pm_developers_only_ok` | PM can list developers only (200) |
| `test_users_list_pm_other_role_403` | PM listing without `?role=DEVELOPER` → 403 |
| `test_users_list_developer_403` | Developer listing users → 403 |
| `test_users_list_tester_403` | Tester listing users → 403 |
| `test_users_list_no_token_401` | No token → 401 |
| `test_users_create_admin_ok` | Admin can create a user (201) |
| `test_users_create_pm_403` | PM creating a user → 403 |
| `test_users_create_no_token_401` | No token → 401 |
| `test_user_detail_get_admin_ok` | Admin can view one user (200) |
| `test_user_detail_get_pm_403` | PM viewing one user → 403 |
| `test_role_change_only_by_admin` | PM role change → 403 (unchanged); admin role change → 200 |
| `test_user_delete_without_issues_deletes` | Delete a user with no issues → 204 (row gone) |
| `test_user_delete_with_issues_deactivates` | Delete a user who has issues → 200, row kept but deactivated |
| `test_user_delete_no_token_401` | No token → 401 |

Real result: all 45 tests passed (`OK`) — see section 7 for the exact output.


## 9. Problems hit and how they were fixed

- **PM developer-list vs "admin only":** the matrix says user management is
  admin-only, but a PM needs the developer list for assignment. We allowed the
  PM one narrow read: `GET /api/users/?role=DEVELOPER`. Any other list request by
  a PM returns 403, so the rule stays tight.
- **Cross-app import:** the Users delete checks whether the user has issues
  (the `Issue` model lives in the `issues` app). To avoid an import problem at
  startup, `Issue` is imported **inside** the `delete` method, not at the top of
  the file.

## 10. Five likely mentor questions (short answers)

1. **Why check roles on the server, not just hide buttons in the app?** Because
   anyone can call the API directly. Hiding a menu is not security; the server
   guard is the real security.
2. **What is the difference between 401 and 403?** 401 = not logged in; 403 =
   logged in but not allowed.
3. **Why can only an admin change a role?** To stop anyone from promoting
   themselves to ADMIN and seeing everything.
4. **Why deactivate instead of delete when a user has issues?** Deleting would
   break the history (who created/owns which issues). Deactivating keeps the data
   but stops the person from logging in.
5. **Why can a PM see the developer list but nothing else under `/users/`?** The
   PM needs developers to assign work, but managing users is an admin job.

## 11. What to show in the demo (screenshots to take)

- Postman: Admin `GET /api/users/` → 200 with the user list.
- Postman: Developer token `GET /api/users/` → **403**.
- Postman: no token `GET /api/users/` → **401**.
- Postman: PM `GET /api/users/?role=DEVELOPER` → 200 (only developers); PM
  `GET /api/users/` → 403.
- Postman: Admin creates a user with a role → 201; then Admin changes that
  role → 200. Show a PM trying the same change → 403.

