/*
 * RoleRoute — guard for pages a single role may open (Phase 4.2).
 * Allowed role  -> show the page.
 * Wrong role    -> the existing "not allowed" page (never a blank screen,
 *                  never a silent redirect).
 *
 * Hiding the page is only convenience: the API re-checks the role on the
 * server (rules.md section 5).
 */

import NotAllowed from '../components/NotAllowed'
import { useAuth } from './AuthContext'

export default function RoleRoute({ roles, children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="center-screen">Loading…</div>
  return roles.includes(user.role) ? children : <NotAllowed />
}
