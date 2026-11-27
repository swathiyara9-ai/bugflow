/*
 * AuthContext holds the logged-in user and the login/register/logout actions.
 * Any page can read the current user + role with the useAuth() hook.
 *
 * On first load, if we have a saved token we call /auth/me/ to restore the user
 * (so a page refresh keeps you logged in).
 */

import { createContext, useContext, useEffect, useState } from 'react'
import api, { clearTokens, getAccessToken, saveTokens } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true) // true until we finish restoring

  // On mount: if a token exists, fetch the current user.
  useEffect(() => {
    let alive = true
    async function restore() {
      if (getAccessToken()) {
        try {
          const res = await api.get('/auth/me/')
          if (alive) setUser(res.data)
        } catch (err) {
          // Token invalid/expired and refresh failed -> client already cleared it.
          clearTokens()
        }
      }
      if (alive) setLoading(false)
    }
    restore()
    return () => {
      alive = false
    }
  }, [])

  // Log in with email + password. remember controls where tokens are stored.
  async function login(email, password, remember) {
    const res = await api.post('/auth/login/', { email, password })
    const { access, refresh, user: loggedInUser } = res.data
    saveTokens(access, refresh, remember)
    setUser(loggedInUser)
    return loggedInUser
  }

  // Register a new account. The backend always creates a TESTER.
  async function register(displayName, email, password, confirmPassword) {
    const res = await api.post('/auth/register/', {
      display_name: displayName,
      email,
      password,
      confirm_password: confirmPassword,
    })
    return res.data
  }

  function updateUser(userData) {
    setUser((prev) => (prev ? { ...prev, ...userData } : userData))
  }

  function logout() {
    clearTokens()
    setUser(null)
  }

  const value = { user, loading, login, register, logout, updateUser, isAuthenticated: !!user }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside an AuthProvider')
  return ctx
}
