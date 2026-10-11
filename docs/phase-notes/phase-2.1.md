# Phase 2.1 – Authentication API

> Phase notes for the mentor evaluation. Plain words, based on the real files
> and real command output in this repo.

## 1. Goal (one sentence)

Let people register and log in with email + password and get a JWT "ticket"
that carries their role, plus a `/me` endpoint that says who is logged in.

## 2. What was built (plain words + analogy)

**Analogy:** Login is like a concert wristband desk. You show your ID and
password (authentication = "who are you?"). If they match, you get a wristband
(a **JWT** token). Later, doors just check the wristband instead of asking for
your ID again. Your wristband also has your role printed on it (ADMIN, PM, etc.),
so doors can decide what you're allowed into (authorization = "what can you do?").

We added four endpoints:

- `POST /api/auth/register/` — make a new account. It **always** becomes a
  TESTER, no matter what role the client tries to send (safety rule).
- `POST /api/auth/login/` — check email + password, return `access`, `refresh`
  tokens and a small `user` object. The **role** is baked into the token.
- `POST /api/auth/refresh/` — swap a valid refresh token for a new access token
  (built into SimpleJWT).
- `GET /api/auth/me/` — return the current user + role (needs a token).

Passwords are always stored **hashed** (scrambled one-way) and are never sent
back in any response.

## 3. How it works, step by step

```
POST /api/auth/login/  {email, password}
   |
   ▼
authenticate(email, password)          check password against the stored hash
   |                                   (also rejects inactive users)
   +-- no match -----> 401 {"detail":"Invalid email or password."}
   |
   ▼ match
RefreshToken.for_user(user)            build the JWT pair (user_id in token)
   +-- add custom claim: role          so the frontend can read the role
   |
   ▼
200 {access, refresh, user{user_id, display_name, email, role}}

GET /api/auth/me/   (Authorization: Bearer <access>)
   |
   ▼
JWT verified ------> 200 user + role
no / bad token -----> 401
```

## 4. Files created or changed

| File | One-line purpose |
|---|---|
| `backend/accounts/serializers.py` | Turns user data to/from JSON and validates register/create/update; hashes passwords |
| `backend/accounts/views.py` | The auth views: register, login (adds the role claim), me |
| `backend/accounts/urls.py` | Maps `/api/auth/register|login|refresh|me` to the views |
| `backend/core/urls.py` | Includes `accounts.urls` under `/api/` (health route kept) |
| `backend/config/settings.py` | Tells SimpleJWT to use `user_id` as the token's user field (our custom PK) |

## 5. Key concepts (mini glossary for this phase)

- **Authentication:** proving *who* you are (email + password).
- **Authorization:** deciding *what* you may do (your role).
- **JWT (JSON Web Token):** a signed ticket the server issues after login; the
  client sends it with each request. It is signed, so it can't be edited without
  the server noticing.
- **Access token vs refresh token:** the access token is short-lived (about 30
  min) and used on every call; the refresh token is longer-lived and used to get
  a new access token without logging in again.
- **Custom claim:** extra data we put inside the JWT. We add `role` so the app
  knows the user's role without another database call.
- **Hashed password:** a one-way scramble. The server never stores or returns
  the real password.
- **`USER_ID_FIELD`:** because our user's primary key is `user_id` (not the
  default `id`), we must tell SimpleJWT to use `user_id`.

## 6. Commands used and what each does

```powershell
cd s:\bugflow\backend
S:\bugflow\backend\venv\Scripts\python.exe manage.py check    # validate the app wiring
S:\bugflow\backend\venv\Scripts\python.exe manage.py test     # run all automated tests
```

## 7. How to verify (with the real result)

A live smoke test (through Django's request stack) printed:

```
== register (becomes TESTER, ignores role=ADMIN) ==
status: 201 body: {'user_id': 'USR-001', 'display_name': 'Reg User',
 'email': 'smoke.reg@example.org', 'role': 'TESTER', 'is_active': True, 'is_staff': False}

== login (developer) ==
status: 200
user: {'user_id': 'USR-SMOKE', ..., 'role': 'DEVELOPER', ...}

== me with token ==
status: 200 body: {..., 'role': 'DEVELOPER', ...}

== users list as DEVELOPER (expect 403) ==
status: 403 body: {"detail":"You do not have permission to perform this action."}

== users list with NO token (expect 401) ==
status: 401
```

Notice: register returns role **TESTER** even though `role: ADMIN` was sent, and
no password/hash ever appears in any response.

## 8. Tests added (names) and the real result

New tests in `backend/accounts/tests.py` (class `AuthTests`):

| Test name | What it checks |
|---|---|
| `test_register_ok_creates_tester` | Register works, role is TESTER, password hashed & not returned |
| `test_register_duplicate_email_400` | Duplicate email is rejected |
| `test_register_password_mismatch_400` | Mismatched passwords are rejected |
| `test_register_weak_password_400` | Weak password `123` is rejected |
| `test_client_cannot_set_its_own_role` | Sending `role: ADMIN` still yields TESTER |
| `test_login_ok_for_each_role` | All 4 roles can log in; tokens + user returned |
| `test_login_token_contains_role_claim` | The JWT actually carries `role` |
| `test_login_wrong_password_401` | Wrong password → 401 |
| `test_login_unknown_email_401` | Unknown email → 401 |
| `test_inactive_user_cannot_login` | Inactive user → 401 |
| `test_refresh_returns_new_access` | Refresh token returns a new access token |
| `test_me_with_token_ok` | `/me` works with a token |
| `test_me_without_token_401` | `/me` without a token → 401 |
| `test_me_with_tampered_token_401` | A tampered token → 401 |

Real result of `manage.py test` (includes the 16 import tests, untouched):

```
Found 45 test(s).
System check identified no issues (0 silenced).
Ran 45 tests in 79.400s

OK
```


## 9. Problems hit and how they were fixed

- **`'User' object has no attribute 'id'`:** SimpleJWT by default reads a field
  called `id` to build the token, but our custom user uses `user_id`. Fixed by
  adding `USER_ID_FIELD = "user_id"` and `USER_ID_CLAIM = "user_id"` to the
  `SIMPLE_JWT` settings, so the token uses `user_id`.

## 10. Five likely mentor questions (short answers)

1. **What is a JWT and why use it?** A signed ticket. After login the server
   signs a token; each later request shows the token and the server trusts it
   without storing a session on the server.
2. **Why is the role in the token?** So the frontend (and any API) can know the
   user's role from the token itself. It's still re-checked on the server for
   security.
3. **Why can't a user choose their own role at registration?** For safety. If
   anyone could sign up as ADMIN they could see/change everything. Only an admin
   can change roles.
4. **What is the difference between access and refresh tokens?** Access is the
   short-lived ticket used on every call; refresh is longer-lived and only used
   to get a new access token.
5. **How are passwords kept safe?** They are stored hashed (one-way scrambled)
   with Django's hasher, and never returned by any API.

## 11. What to show in the demo (screenshots to take)

- Postman/browser: `POST /api/auth/register/` → 201 with role TESTER.
- `POST /api/auth/login/` for each of the 4 demo roles → 200 with tokens + role.
- Wrong password → 401 message.
- `GET /api/auth/me/` with the token → the user; without the token → 401.

