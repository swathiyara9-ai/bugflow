/* Settings.jsx
 * Settings page for all logged-in roles.
 * Reads user from AuthContext and shows:
 *   - A card "My Account": Name (display_name), Email, Role, User ID.
 *   - A card "What my role can do": a short plain list for the user's role.
 *   - A card "About BugFlow": Milestone 2 - Workflow Automation and Collaboration;
 *     Backend Django REST Framework with PostgreSQL; Frontend React (Vite);
 *     "Data in this demo is synthetic."
 *   - A Logout button using the existing logout function from AuthContext.
 * Uses existing page, card and button CSS classes; do not add new CSS unless unavoidable (then add a few lines at the END of styles.css only).
 */
import React from 'react'
import { useAuth } from '../auth/AuthContext'

const Settings = () => {
  const { user } = useAuth()

  const roleCapabilities = {
    ADMIN: [
      'manage users',
      'manage projects',
      'manage issues',
      'manage sprints',
      'manage reports',
      'manage database page',
    ],
    PROJECT_MANAGER: [
      'projects',
      'issues',
      'assign issues',
      'sprints and backlog',
      'reports',
    ],
    DEVELOPER: [
      'view and update assigned issues',
      'comment and attach files',
      'view sprint boards',
    ],
    TESTER: [
      'report issues',
      'verify fixes',
      'comment and attach files',
      'view sprint boards',
    ],
  }

  const roleCapabilitiesList = roleCapabilities[user.role] || []

  return (
    <div className="settings-page">
      <h2 className="page-title">Settings</h2>

      {/* My Account card */}
      <div className="card">
        <h3>My Account</h3>
        <div className="card-content">
          <div className="field-row">
            <span className="field-label">Name</span>
            <span className="field-value">{user.display_name}</span>
          </div>
          <div className="field-row">
            <span className="field-label">Email</span>
            <span className="field-value">{user.email}</span>
          </div>
          <div className="field-row">
            <span className="field-label">Role</span>
            <span className="field-value">{user.role}</span>
          </div>
          <div className="field-row">
            <span className="field-label">User ID</span>
            <span className="field-value">{user.user_id}</span>
          </div>
        </div>
      </div>

      {/* What my role can do card */}
      <div className="card">
        <h3>What my role can do</h3>
        <div className="card-content">
          <ul>
            {roleCapabilitiesList.map((capability, index) => (
              <li key={index}>{capability}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* About BugFlow card */}
      <div className="card">
        <h3>About BugFlow</h3>
        <div className="card-content">
          <p>Milestone 2 - Workflow Automation and Collaboration</p>
          <p>Backend Django REST Framework with PostgreSQL</p>
          <p>Frontend React (Vite)</p>
          <p>Data in this demo is synthetic.</p>
        </div>
      </div>
    </div>
  )
}

export default Settings