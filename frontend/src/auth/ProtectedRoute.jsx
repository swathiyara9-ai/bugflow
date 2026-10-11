/*
 * ProtectedRoute guards a page.
 *   - not logged in            -> redirect to /login
 *   - logged in, role allowed  -> show the page
 *   - logged in, role blocked  -> redirect to /dashboard (or /login)
 *
 * This only hides screens; the backend API is the real security (rules.md §5).
 */

import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from './AuthContext'

export default function ProtectedRoute({ children, allowedRoles = null }) {
  const { isAuthenticated, user, loading } = useAuth()
  const location = useLocation()

  // Wait until we've checked for a saved token, so a refresh doesn't bounce you.
  if (loading) {
    return <div className="center-screen">Loading…</div>
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    // Logged in but wrong role: send to the dashboard they are allowed to see.
    return <Navigate to="/dashboard" replace />
  }

  return children
}
