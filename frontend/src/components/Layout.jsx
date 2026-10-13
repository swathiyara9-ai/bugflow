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

// Role menus (prd.md section 7). Sprints / Comments / Settings are the
// "coming in a later milestone" placeholder page.
const MENUS = {
  ADMIN: [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/projects', label: 'Projects' },
    { to: '/issues', label: 'Issues', kind: 'issues' },
    { to: '/users', label: 'Users' },
    { to: '/reports', label: 'Reports' },
    { to: '/database', label: 'Database' },
    { to: '/coming-soon?feature=Settings', label: 'Settings' },
  ],
  PROJECT_MANAGER: [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/projects', label: 'Projects' },
    { to: '/issues', label: 'Issues', kind: 'issues' },
    { to: '/coming-soon?feature=Sprints', label: 'Sprints' },
    { to: '/reports', label: 'Reports' },
  ],
  DEVELOPER: [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/my-issues', label: 'My Issues' },
    { to: '/projects', label: 'Projects' },
    { to: '/coming-soon?feature=Comments', label: 'Comments' },
  ],
  TESTER: [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/issues/new', label: 'Report Issue', kind: 'new' },
    { to: '/reported-issues', label: 'Reported Issues' },
    { to: '/my-tests', label: 'My Tests' },
    { to: '/issues', label: 'Issues', kind: 'issues' },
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
  function linkClass(item) {
    return ({ isActive }) => {
      if (item.kind === 'issues') {
        return isActive && pathname !== '/issues/new' ? 'active' : ''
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

