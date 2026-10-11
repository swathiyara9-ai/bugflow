/*
 * Register page (prd.md section 12): Full Name, Email, Password, Confirm
 * Password. There is NO role field — new accounts always become TESTER.
 * On success we go to the login page (the user then signs in).
 */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { apiErrorMessage } from '../api/client'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()

  const [displayName, setDisplayName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  function validate() {
    const errors = {}
    if (!displayName.trim()) errors.displayName = 'Full name is required.'
    if (!email.trim()) errors.email = 'Email is required.'
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))
      errors.email = 'Enter a valid email address.'
    if (!password) errors.password = 'Password is required.'
    else if (password.length < 8) errors.password = 'Use at least 8 characters.'
    if (!confirmPassword) errors.confirmPassword = 'Please confirm your password.'
    else if (password && password !== confirmPassword)
      errors.confirmPassword = 'Passwords do not match.'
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
      await register(displayName, email, password, confirmPassword)
      // Account created (as TESTER). Send to login so they can sign in.
      navigate('/login', { replace: true, state: { registered: email } })
    } catch (err) {
      setFormError(apiErrorMessage(err, 'Could not create your account.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-page">
      <aside className="auth-panel">
        <div className="brand">
          <div className="brand-logo">🐞</div>
          <h1>BugFlow</h1>
        </div>
        <p className="tagline">Join your team and start tracking issues today.</p>
        <ul className="panel-points">
          <li>New accounts start as Tester</li>
          <li>Your role is set by an admin later</li>
        </ul>
      </aside>

      <main className="auth-form-wrap">
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          <h2>Create account</h2>
          <p className="muted">Register a new account. New users join as Testers.</p>

          {formError && <div className="alert alert-error">{formError}</div>}

          <label htmlFor="displayName">Full Name</label>
          <input
            id="displayName"
            type="text"
            value={displayName}
            autoComplete="name"
            onChange={(e) => setDisplayName(e.target.value)}
            placeholder="Jane Doe"
          />
          {fieldErrors.displayName && (
            <div className="field-error">{fieldErrors.displayName}</div>
          )}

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
            autoComplete="new-password"
            onChange={(e) => setPassword(e.target.value)}
            placeholder="At least 8 characters"
          />
          {fieldErrors.password && (
            <div className="field-error">{fieldErrors.password}</div>
          )}

          <label htmlFor="confirmPassword">Confirm Password</label>
          <input
            id="confirmPassword"
            type="password"
            value={confirmPassword}
            autoComplete="new-password"
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Re-enter your password"
          />
          {fieldErrors.confirmPassword && (
            <div className="field-error">{fieldErrors.confirmPassword}</div>
          )}

          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting ? 'Creating…' : 'Register'}
          </button>

          <p className="muted center">
            Already have an account? <Link to="/login">Back to login</Link>
          </p>
        </form>
      </main>
    </div>
  )
}
