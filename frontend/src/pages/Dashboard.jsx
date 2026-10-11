/*
 * Simple Dashboard placeholder for Phase 2.3 (prd.md section 12).
 * Shows the logged-in user's name and role, plus a Logout button.
 * The real role-specific dashboard with counts and charts comes in Phase 4.2.
 */

import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

export default function Dashboard() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="center-screen">
      <div className="dashboard-card">
        <h1>Dashboard</h1>
        <p>
          Welcome, <strong>{user.display_name}</strong>
        </p>
        <p>
          Your role: <span className="role-pill">{user.role}</span>
        </p>
        <p className="muted">
          Issue lists and role dashboards arrive in the next phases.
        </p>
        <button className="btn btn-secondary" onClick={handleLogout}>
          Logout
        </button>
      </div>
    </div>
  )
}
