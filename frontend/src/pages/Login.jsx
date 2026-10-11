/*
 * Login page (prd.md section 12): left dark navy panel with the BugFlow name and
 * tagline; right white form with Email, Password, Remember me, Login button, and
 * a Register link. Handles loading / error states and shows the server message.
 */

import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { apiErrorMessage } from '../api/client'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [remember, setRemember] = useState(false)
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  function validate() {
    const errors = {}
    if (!email.trim()) errors.email = 'Email is required.'
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))
      errors.email = 'Enter a valid email address.'
    if (!password) errors.password = 'Password is required.'
    return errors
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setFormError('')
    const errors = validate()
    setFieldErrors(errors)
    if (Object.keys(errors).length > 0) return

    setSubmitting(true)
    try {
      await login(email, password, remember)
      // Send the user to the Login Successful screen (prd.md section 12).
      const dest = location.state && location.state.from ? location.state.from : '/login-success'
      navigate(dest, { replace: true })
    } catch (err) {
      // Show the server's message, e.g. "Invalid email or password."
      setFormError(apiErrorMessage(err, 'Invalid email or password.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-page">
      {/* Left dark panel */}
      <aside className="auth-panel">
        <div className="brand">
          <div className="brand-logo">🐞</div>
          <h1>BugFlow</h1>
        </div>
        <p className="tagline">Track every bug from report to close — all in one place.</p>
        <ul className="panel-points">
          <li>Report → Prioritize → Assign → Fix → Test → Close</li>
          <li>Role-based access for the whole team</li>
        </ul>
      </aside>

      {/* Right white form */}
      <main className="auth-form-wrap">
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          <h2>Sign in</h2>
          <p className="muted">Welcome back. Please log in to your account.</p>

          {formError && <div className="alert alert-error">{formError}</div>}

          <label htmlFor="email">Email</label>
          <input
            id="email"
            type="email"
            value={email}
            autoComplete="email"
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
          />
          {fieldErrors.email && <div className="field-error">{fieldErrors.email}</div>}

          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            autoComplete="current-password"
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Your password"
          />
          {fieldErrors.password && <div className="field-error">{fieldErrors.password}</div>}

          <label className="checkbox">
            <input
              type="checkbox"
              checked={remember}
              onChange={(e) => setRemember(e.target.checked)}
            />
            Remember me
          </label>

          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting ? 'Signing in…' : 'Login'}
          </button>

          <p className="muted center">
            Don&apos;t have an account? <Link to="/register">Register</Link>
          </p>
        </form>
      </main>
    </div>
  )
}
