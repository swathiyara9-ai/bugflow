/*
 * LoginSuccess screen (prd.md section 12).
 * Shows "Login Successful", the user's role, and the text
 * "Token: Generated (JWT)" — it NEVER shows the token itself (rules.md §5).
 * The "Go to Dashboard" button continues into the app.
 */

import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

export default function LoginSuccess() {
  const { user } = useAuth()
  const navigate = useNavigate()

  // If someone opens this page without being logged in, send them to login.
  if (!user) {
    navigate('/login', { replace: true })
    return null
  }

  return (
    <div className="center-screen">
      <div className="success-card">
        <div className="success-check">✓</div>
        <h1>Login Successful</h1>
        <p className="success-role">
          Role: <strong>{user.role}</strong>
        </p>
        <p className="muted">Token: Generated (JWT)</p>
        <button className="btn btn-primary" onClick={() => navigate('/dashboard')}>
          Go to Dashboard
        </button>
      </div>
    </div>
  )
}
