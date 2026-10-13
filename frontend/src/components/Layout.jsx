/*
 * Layout: the dark navy sidebar + top bar used by all logged-in pages.
 * Sidebar: Dashboard, Issues, Create Issue (hidden for DEVELOPER), Logout.
 * The full role menus arrive in Phase 4.2; this stays simple for now.
 */

import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  const canCreate = user.role !== 'DEVELOPER'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <span className="brand-logo">🐞</span> BugFlow
        </div>
        <nav>
          <NavLink to="/dashboard" className={({ isActive }) => (isActive ? 'active' : '')}>
            Dashboard
          </NavLink>
          <NavLink
            to="/issues"
            className={({ isActive }) =>
              // NavLink matches /issues partially, so it would also light up on
              // /issues/new (where "Create Issue" is already active). Exclude that
              // one path: /issues, /issues/:id and /issues/:id/edit stay active.
              isActive && pathname !== '/issues/new' ? 'active' : ''
            }
          >
            Issues
          </NavLink>
          {canCreate && (
            <NavLink
              to="/issues/new"
              end
              className={({ isActive }) => (isActive ? 'active' : '')}
            >
              Create Issue
            </NavLink>
          )}
          <button type="button" className="sidebar-link logout" onClick={handleLogout}>
            Logout
          </button>
        </nav>
      </aside>

      <div className="main-col">
        <header className="topbar">
          <div className="topbar-user">
            <span className="topbar-name">{user.display_name}</span>
            <span className="role-pill">{user.role}</span>
          </div>
        </header>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
