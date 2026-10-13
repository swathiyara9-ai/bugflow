/*
 * Simple Dashboard placeholder (Phase 2.3, kept for Phase 3.3).
 * Now sits inside the shared Layout (sidebar + top bar), so it no longer
 * needs its own Logout button. The real role-specific dashboard with counts
 * and charts comes in Phase 4.2.
 */

import { useAuth } from '../auth/AuthContext'

export default function Dashboard() {
  const { user } = useAuth()

  return (
    <div className="page">
      <h1>Dashboard</h1>
      <div className="card dashboard-placeholder">
        <p>
          Welcome, <strong>{user.display_name}</strong>
        </p>
        <p>
          Your role: <span className="role-pill">{user.role}</span>
        </p>
        <p className="muted">
          Role dashboards with counts and charts arrive in Phase 4.2. For now, open Issues to
          work with real data.
        </p>
      </div>
    </div>
  )
}
