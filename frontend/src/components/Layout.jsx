/*
 * Layout: the dark navy sidebar + top bar used by all logged-in pages
 * (Phase 4.2: full role menus from prd.md section 7).
 *
 * Each role gets its own menu; the sidebar ends with Logout, and the top bar
 * shows a decorative bell, the user's name and role, and Logout.
 * The "Issues" item lights up for /issues, /issues/:id and /issues/:id/edit
 * but never for /issues/new (where the TESTER's "Report Issue" item is active
 * instead) — no double highlights anywhere.
 */

import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

// Role menus (prd.md section 7).
//   - ADMIN: adds Sprints + Backlog; Settings stays a placeholder.
//   - PROJECT_MANAGER: replaces placeholder Sprints with real /sprints; adds Backlog.
//   - DEVELOPER + TESTER: get Sprints (read-only); the old Comments placeholder is removed.
// Settings stays a placeholder for ADMIN.
const MENUS = {
  ADMIN: [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/projects', label: 'Projects' },
    { to: '/issues', label: 'Issues', kind: 'issues' },
    { to: '/users', label: 'Users' },
    { to: '/reports', label: 'Reports' },
    { to: '/database', label: 'Database' },
    { to: '/sprints', label: 'Sprints', kind: 'sprints' },
    { to: '/backlog', label: 'Backlog' },
    { to: '/coming-soon?feature=Settings', label: 'Settings' },
  ],
  PROJECT_MANAGER: [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/projects', label: 'Projects' },
    { to: '/issues', label: 'Issues', kind: 'issues' },
    { to: '/sprints', label: 'Sprints', kind: 'sprints' },
    { to: '/reports', label: 'Reports' },
    { to: '/backlog', label: 'Backlog' },
     { to: '/settings', label: 'Settings' },
   ],
  DEVELOPER: [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/my-issues', label: 'My Issues' },
    { to: '/projects', label: 'Projects' },
    { to: '/sprints', label: 'Sprints', kind: 'sprints' },
    { to: '/settings', label: 'Settings' },
  ],
  TESTER: [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/issues/new', label: 'Report Issue', kind: 'new' },
    { to: '/reported-issues', label: 'Reported Issues' },
    { to: '/my-tests', label: 'My Tests' },
    { to: '/issues', label: 'Issues', kind: 'issues' },
    { to: '/sprints', label: 'Sprints', kind: 'sprints' },
    { to: '/settings', label: 'Settings' },
  ],
}

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  // NavLink matches /issues partially, so it would also light up on
  // /issues/new (where the tester's "Report Issue" item belongs instead).
  // Likewise, /sprints should not stay highlighted when viewing /sprints/:id.
  function linkClass(item) {
    return ({ isActive }) => {
      if (item.kind === 'issues') {
        return isActive && pathname !== '/issues/new' ? 'active' : ''
      }
      if (item.kind === 'sprints') {
        return isActive && pathname !== '/sprints/new' && !pathname.startsWith('/sprints/') ? 'active' : ''
      }
      return isActive ? 'active' : ''
    }
  }

  const menu = MENUS[user.role] || []

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <span className="brand-logo">🐞</span> BugFlow
        </div>
        <nav>
          {menu.map((item) => (
            <NavLink
              key={item.label}
              to={item.to}
              end={item.kind === 'new'}
              className={linkClass(item)}
            >
              {item.label}
            </NavLink>
          ))}
          <button type="button" className="sidebar-link logout" onClick={handleLogout}>
            Logout
          </button>
        </nav>
      </aside>

      <div className="main-col">
        <header className="topbar">
          {/* Decorative notification bell (prd.md section 12 — no real notifications in M1). */}
          <span className="topbar-bell" title="Notifications (decorative)">🔔</span>
          <div className="topbar-user">
            <span className="topbar-name">{user.display_name}</span>
            <span className="role-pill">{user.role}</span>
            <button
              type="button"
              className="btn btn-sm btn-secondary topbar-logout"
              onClick={handleLogout}
            >
              Logout
            </button>
          </div>
        </header>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

