# Phase 2.3 – Frontend Auth (React + Vite)

> Phase notes for the mentor evaluation. Plain words, based on the real files
> and real command output in this repo.

## 1. Goal (one sentence)

Build the React (Vite) frontend screens for login and registration: a Login
page, a Register page, a "Login Successful" screen, and a simple Dashboard
placeholder — all talking to the backend auth API with a JWT.

## 2. What was built (plain words + analogy)

**Analogy:** The backend (Phases 2.1/2.2) is the club's front desk that checks
IDs and hands out wristbands. Phase 2.3 builds the actual **door and lobby** the
user sees: a sign-in form, a sign-up form, a "welcome!" screen, and a lobby page
that says who you are. One doorman (a single **API client**) carries your
wristband (the JWT) on every request so the desk keeps recognising you.

We built:

- **`src/api/client.js`** — one axios client. It reads the backend URL from
  `VITE_API_URL`, adds `Authorization: Bearer <token>` to every request, and if a
  request gets a 401 it tries to **refresh the token once**; if that fails it
  logs you out and returns you to `/login`.
- **`src/auth/AuthContext.jsx`** — remembers who is logged in (the user + role)
  and offers `login`, `register`, `logout`. On a page refresh it calls
  `/auth/me/` to restore the session.
- **`src/auth/ProtectedRoute.jsx`** — a guard that sends you to `/login` if you
  are not logged in (and can restrict a page to certain roles).
- **Pages** matching prd.md section 12: Login (left dark panel, Remember me),
  Register (no role field), LoginSuccess (shows role, says "Token: Generated
  (JWT)" as text only — never the token), and a simple Dashboard placeholder.
- **Routes**: `/login`, `/register`, `/login-success`, `/dashboard` (protected).
  `/` redirects to `/dashboard` if logged in, else `/login`.

## 3. How it works, step by step

```
User opens the app  -->  "/"  -->  logged in?  --yes--> /dashboard
                                             \--no---> /login

Login form  --POST /auth/login/-->  client adds Bearer token to later calls
   |                                  save access+refresh (localStorage if
   |                                  "Remember me", else sessionStorage)
   v
/login-success  --"Go to Dashboard"--> /dashboard (protected)

Any protected API call:
   client attaches Bearer <access>
   |-- 200 --> ok
   \-- 401 --> POST /auth/refresh/ once
                |-- ok    --> retry the original call with the new token
                \-- fail  --> clear tokens, go to /login
```

## 4. Files created or changed

| File | One-line purpose |
|---|---|
| `frontend/package.json` | Project manifest: React, react-router-dom, axios, Vite (pinned versions) |
| `frontend/vite.config.js` | Vite config; dev server runs on port 5173 (matches CORS) |
| `frontend/index.html` | The single HTML page the React app mounts into |
| `frontend/.env.example` | Template with `VITE_API_URL=http://localhost:8000/api` |
| `frontend/src/main.jsx` | App entry: BrowserRouter + AuthProvider + styles |
| `frontend/src/App.jsx` | Routes and the `/` redirect |
| `frontend/src/api/client.js` | The one axios client (Bearer token + 401 refresh + error helper) |
| `frontend/src/auth/AuthContext.jsx` | Holds the current user/role; login, register, logout; restores on refresh |
| `frontend/src/auth/ProtectedRoute.jsx` | Route guard (login + optional allowed roles) |
| `frontend/src/pages/Login.jsx` | Login screen (dark panel, Remember me, validation, server errors) |
| `frontend/src/pages/Register.jsx` | Register screen (no role field; new users become TESTER) |
| `frontend/src/pages/LoginSuccess.jsx` | "Login Successful" + role + "Token: Generated (JWT)" text only |
| `frontend/src/pages/Dashboard.jsx` | Simple placeholder dashboard (name, role, Logout) |
| `frontend/src/styles.css` | Simple CSS: dark navy, white, blue buttons |

> No backend code was changed. The CORS setting in `backend/config/settings.py`
> already reads `CORS_ALLOWED_ORIGINS` from `.env`, and `.env.example` shows
> exactly `http://localhost:5173` (frontend origin only) — so it was already
> correct and needed no change.

## 5. Key concepts (mini glossary for this phase)

- **Vite:** the dev tool that runs and builds the React app; the dev server is
  on port 5173.
- **React component:** a reusable piece of UI (a page or a form).
- **React Router:** lets the app show different pages at different URLs without a
  full reload (`/login`, `/dashboard`, …).
- **axios client:** a preconfigured HTTP tool. We set the base URL once and reuse
  it everywhere (rules.md section 8: one client, no scattered fetch calls).
- **Interceptor:** a hook axios runs on every request/response. We use it to add
  the token and to handle 401s.
- **Context (AuthContext):** a shared store so any page can read the logged-in
  user without passing props down by hand.
- **localStorage vs sessionStorage:** `localStorage` survives closing the browser
  (used when "Remember me" is checked); `sessionStorage` is cleared when the tab
  closes (used otherwise).
- **Protected route:** a wrapper that blocks a page unless you're logged in (and,
  optionally, have the right role).

## 6. Commands used and what each does

```powershell
cd s:\bugflow\frontend
npm install        # download the packages listed in package.json
npm run build      # build the app for production (checks for errors)
npm run dev        # start the dev server at http://localhost:5173
```

## 7. How to verify (with the real result)

**Build (real output):**
```
vite v5.4.8 building for production...
✓ 91 modules transformed.
dist/index.html                    0.40 kB
dist/assets/index-Bz_GrAZQ.css     3.01 kB
dist/assets/index-CvyeEvoj.js    209.07 kB
✓ built in 3.56s
```

**Dev server (real output):**
```
VITE v5.4.8  ready in 591 ms
➜  Local:   http://localhost:5173/
```

**Files git will track** (`git add --dry-run`): only the source, `package.json`,
`package-lock.json`, `.env.example`, `index.html`, `vite.config.js`. `node_modules/`,
`dist/` and any `.env` are **not** listed — they are git-ignored (verified).

## 8. Tests added (names) and the real result

No automated frontend tests were added in this phase (the project keeps the
front-end check manual — rules.md section 9). Verification is the successful
build and dev server above, plus the manual browser walkthrough below.


## 9. Problems hit and how they were fixed

- **`npm create vite` hung:** the interactive scaffolder waits for prompts, which
  doesn't work in a non-interactive shell. Instead of the wizard, we created the
  Vite project files by hand (`package.json`, `vite.config.js`, `index.html`,
  `src/…`) and then ran `npm install`. The build and dev server confirm the
  hand-made project is valid.
- **Backend must run for login to work:** the frontend calls
  `http://localhost:8000/api`. For a live login, start the Django server too
  (`python manage.py runserver`). The build itself does not need the backend.

## 10. Five likely mentor questions (short answers)

1. **Why one axios client instead of `fetch` everywhere?** So every request gets
   the token and the 401-refresh logic in one place — easier to read and maintain.
2. **What happens when my token expires?** The client catches the 401, calls
   `/auth/refresh/` once for a new access token, and retries the request. If
   refresh fails, it logs you out and returns you to `/login`.
3. **Where are the tokens stored, and why two options?** In `localStorage` if
   "Remember me" is checked (survives closing the browser), else `sessionStorage`
   (cleared when the tab closes). We never display the token anywhere.
4. **Is hiding pages in React enough for security?** No — it only hides screens.
   The backend still checks the role on every API call (rules.md section 5). The
   server is the real security.
5. **Why does Register have no role field?** Because self-registration must always
   create a TESTER; only an admin can change a role later.

## 11. What to show in the demo (screenshots to take)

- The Login page (dark left panel + white form).
- Register a new account, then log in with it.
- Log in as each of the 4 demo roles; the "Login Successful" screen shows the
  correct role and "Token: Generated (JWT)".
- Enter a wrong password and show the error message.
- The Dashboard placeholder showing name + role, and the Logout button returning
  to the login page.

