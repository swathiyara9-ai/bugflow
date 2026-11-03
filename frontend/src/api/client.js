/*
 * The single axios client for the whole app (rules.md section 8: no scattered
 * fetch calls). It reads the backend base URL from VITE_API_URL, attaches the
 * JWT to every request, and handles expired tokens:
 *   - on a 401 it tries POST /auth/refresh/ once;
 *   - if that also fails it clears the session and sends the user to /login.
 *
 * Tokens live in the browser's storage, which we read/write here through small
 * helpers so the auth layer and this client agree on where tokens are kept.
 */

import axios from 'axios'

// Base URL comes from VITE_API_URL (see .env.example). Fall back to the local
// dev backend so the app still works if the env var is missing.
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

const ACCESS_KEY = 'bugflow_access'
const REFRESH_KEY = 'bugflow_refresh'

/* ------------------------------------------------------------------ */
/* Token storage helpers                                              */
/* ------------------------------------------------------------------ */

/*
 * "Remember me" decides WHERE tokens are stored:
 *   - checked   -> localStorage  (survives closing the browser)
 *   - unchecked -> sessionStorage (cleared when the tab closes)
 * We remember the choice so refresh can write back to the same place.
 */
function currentStore() {
  return localStorage.getItem('bugflow_remember') === 'session'
    ? sessionStorage
    : localStorage
}

export function getAccessToken() {
  // Check both stores so a token is found no matter where it was saved.
  return (
    localStorage.getItem(ACCESS_KEY) || sessionStorage.getItem(ACCESS_KEY) || null
  )
}

export function getRefreshToken() {
  return (
    localStorage.getItem(REFRESH_KEY) || sessionStorage.getItem(REFRESH_KEY) || null
  )
}

/*
 * Save tokens. remember=true -> localStorage, else sessionStorage.
 * We always clear both first so a re-login doesn't leave a stale token behind.
 */
export function saveTokens(access, refresh, remember) {
  clearTokens()
  const store = remember ? localStorage : sessionStorage
  localStorage.setItem('bugflow_remember', remember ? 'local' : 'session')
  store.setItem(ACCESS_KEY, access)
  store.setItem(REFRESH_KEY, refresh)
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
  sessionStorage.removeItem(ACCESS_KEY)
  sessionStorage.removeItem(REFRESH_KEY)
  localStorage.removeItem('bugflow_remember')
}

/* ------------------------------------------------------------------ */
/* The axios instance + interceptors                                  */
/* ------------------------------------------------------------------ */

const api = axios.create({ baseURL: API_URL })

// Attach the access token to every request, if we have one.
api.interceptors.request.use((config) => {
  const token = getAccessToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// True while a refresh is in flight, so several 401s share one refresh call.
let isRefreshing = false
// Requests that hit 401 while refreshing wait here, then retry with the new token.
let waiters = []

function onRefreshed(newToken) {
  waiters.forEach((resolve) => resolve(newToken))
  waiters = []
}

function onRefreshFailed() {
  waiters.forEach((resolve) => resolve(null))
  waiters = []
}

function goToLogin() {
  // Full reload to /login guarantees a clean, logged-out app state.
  if (window.location.pathname !== '/login') {
    window.location.assign('/login')
  }
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const status = error.response ? error.response.status : null

    // Only handle a 401, and only once per request, and never for the auth
    // endpoints themselves (otherwise login/refresh failures would loop).
    const isAuthCall =
      original &&
      original.url &&
      (original.url.includes('/auth/login') ||
        original.url.includes('/auth/refresh'))

    if (status === 401 && original && !original._retry && !isAuthCall) {
      original._retry = true

      if (isRefreshing) {
        // A refresh is already happening: wait for it, then retry (or give up).
        const newToken = await new Promise((resolve) => waiters.push(resolve))
        if (newToken) {
          original.headers.Authorization = `Bearer ${newToken}`
          return api(original)
        }
        return Promise.reject(error)
      }

      isRefreshing = true
      try {
        const refresh = getRefreshToken()
        if (!refresh) throw new Error('no refresh token')
        const res = await axios.post(`${API_URL}/auth/refresh/`, { refresh })
        const newAccess = res.data.access
        // Save the new access token in the same store we already used.
        currentStore().setItem(ACCESS_KEY, newAccess)
        onRefreshed(newAccess)
        original.headers.Authorization = `Bearer ${newAccess}`
        return api(original)
      } catch (refreshError) {
        // Refresh failed: the session is truly over.
        clearTokens()
        onRefreshFailed()
        goToLogin()
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  },
)

export default api

/*
 * Small helper to turn an axios error into a friendly message.
 * The backend sends {"detail": "..."} or field errors like {"email": ["..."]}.
 */
export function apiErrorMessage(err, fallback = 'Something went wrong. Please try again.') {
  const response = err && err.response
  const status = response ? response.status : null
  const data = response && response.data

  // If the error body is not JSON, show a safe generic message instead of raw text.
  if (data === undefined || data === null || (typeof data === 'string' && !data.startsWith('{'))) {
    return status ? `Server error (${status})` : fallback
  }
  if (typeof data === 'string') return data
  if (data.detail) return data.detail
  // Field errors: take the first message from the first field.
  const firstKey = Object.keys(data)[0]
  if (firstKey) {
    const messages = data[firstKey]
    if (Array.isArray(messages)) return messages[0]
    if (typeof messages === 'string') return messages
  }
  return fallback
}

