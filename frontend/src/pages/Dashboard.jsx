/*
 * Dashboard (/dashboard) — Phase 4.2 role-specific dashboards.
 * Calls GET /dashboard/summary/ (the Phase 4.1 API) and renders a different
 * set of cards / chart / tables per role, using the field names EXACTLY as
 * the API returns them (architecture.md section 6).
 * The ADMIN and PM status cards link to /issues?status=<name>, which the
 * issues table reads from the URL (Phase 4.3). Loading, error and empty
 * states are all handled.
 */

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { PriorityBadge, StatusBadge } from '../components/Badges'
import { DonutChart } from '../components/Charts'
import SummaryCard from '../components/SummaryCard'

const STATUSES = ['Open', 'In Progress', 'Testing', 'Resolved', 'Closed']

// The shared "Issues by Status" donut (ADMIN + PM), total in the middle.
function StatusDonut({ byStatus }) {
  const data = STATUSES.map((name) => ({ name, value: byStatus[name] || 0 }))
  const total = data.reduce((sum, row) => sum + row.value, 0)
  return <DonutChart data={data} total={total} />
}

// One linked status card per status, e.g. "Open 114" -> /issues?status=Open.
function StatusCards({ byStatus }) {
  return STATUSES.map((name) => (
    <SummaryCard
      key={name}
      label={name}
      value={byStatus[name] || 0}
      to={`/issues?status=${encodeURIComponent(name)}`}
      tone={name}
    />
  ))
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    api
      .get('/dashboard/summary/')
      .then((res) => {
        if (alive) setData(res.data)
      })
      .catch((err) => {
        if (alive) setError(apiErrorMessage(err, 'Could not load the dashboard.'))
      })
      .finally(() => {
        if (alive) setLoading(false)
      })
    return () => {
      alive = false
    }
  }, [])

  if (loading) {
    return (
      <div className="page">
        <div className="center-note">Loading…</div>
      </div>
    )
  }
  if (error) {
    return (
      <div className="page">
        <div className="alert alert-error">{error}</div>
      </div>
    )
  }
  if (!data) return null

  return (
    <div className="page">
      <h1>Dashboard</h1>
      {data.role === 'ADMIN' && <AdminDashboard data={data} />}
      {data.role === 'PROJECT_MANAGER' && <PmDashboard data={data} />}
      {data.role === 'DEVELOPER' && <DeveloperDashboard data={data} />}
      {data.role === 'TESTER' && <TesterDashboard data={data} />}
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* ADMIN: totals for everything + two "recent" tables                  */
/* ------------------------------------------------------------------ */

function AdminDashboard({ data }) {
  return (
    <>
      <div className="stat-grid">
        <SummaryCard label="Total Users" value={data.total_users} to="/users" tone="In Progress" />
        <SummaryCard label="Total Projects" value={data.total_projects} to="/projects" tone="In Progress" />
        <SummaryCard label="Total Issues" value={data.total_issues} tone="Total" />
        <StatusCards byStatus={data.by_status} />
      </div>

      <div className="card">
        <h2 className="card-title">Issues by Status</h2>
        <StatusDonut byStatus={data.by_status} />
      </div>

      <div className="two-col">
        <div className="card">
          <div className="card-head">
            <h2 className="card-title">Recent Issues</h2>
            <Link to="/issues">View All</Link>
          </div>
          {data.recent_issues.length === 0 ? (
            <div className="empty-state">No issues yet</div>
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Title</th>
                    <th>Type</th>
                    <th>Status</th>
                    <th>Priority</th>
                  </tr>
                </thead>
                <tbody>
                  {data.recent_issues.map((row) => (
                    <tr key={row.issue_id}>
                      <td>
                        <Link to={`/issues/${row.issue_id}`}>{row.issue_id}</Link>
                      </td>
                      <td className="title-cell">{row.title}</td>
                      <td>{row.issue_type}</td>
                      <td>
                        <StatusBadge status={row.status} />
                      </td>
                      <td>
                        <PriorityBadge code={row.priority} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <h2 className="card-title">Recent Users</h2>
          {data.recent_users.length === 0 ? (
            <div className="empty-state">No users yet</div>
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                  </tr>
                </thead>
                <tbody>
                  {data.recent_users.map((row) => (
                    <tr key={row.email}>
                      <td>{row.display_name}</td>
                      <td>{row.email}</td>
                      <td>
                        <span className="role-pill">{row.role}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </>
  )
}

/* ------------------------------------------------------------------ */
/* PROJECT_MANAGER: their projects only + project overview table       */
/* ------------------------------------------------------------------ */

function PmDashboard({ data }) {
  return (
    <>
      <div className="stat-grid">
        <SummaryCard label="My Projects" value={data.my_projects} tone="In Progress" />
        <SummaryCard label="Total Issues" value={data.total_issues} tone="Total" />
        <StatusCards byStatus={data.by_status} />
      </div>

      <div className="card">
        <h2 className="card-title">Issues by Status</h2>
        <StatusDonut byStatus={data.by_status} />
      </div>

      <div className="card">
        <h2 className="card-title">Project Overview</h2>
        {data.project_overview.length === 0 ? (
          <div className="empty-state">You do not manage any projects yet</div>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Project Name</th>
                  <th>Total Issues</th>
                  <th>Open</th>
                  <th>In Progress</th>
                </tr>
              </thead>
              <tbody>
                {data.project_overview.map((row) => (
                  <tr key={row.project_id}>
                    <td>{row.project_name}</td>
                    <td>{row.total_issues}</td>
                    <td>{row.open}</td>
                    <td>{row.in_progress}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  )
}

/* ------------------------------------------------------------------ */
/* DEVELOPER: their assigned issues only                               */
/* ------------------------------------------------------------------ */

function DeveloperDashboard({ data }) {
  return (
    <>
      <div className="stat-grid">
        <SummaryCard label="Assigned Issues" value={data.assigned_issues} tone="Total" />
        <SummaryCard label="In Progress" value={data.by_status['In Progress'] || 0} tone="In Progress" />
        <SummaryCard label="Resolved" value={data.by_status.Resolved || 0} tone="Resolved" />
        <SummaryCard label="Closed" value={data.by_status.Closed || 0} tone="Closed" />
      </div>

      <div className="card">
        <h2 className="card-title">My Assigned Issues</h2>
        {data.my_assigned_issues.length === 0 ? (
          <div className="empty-state">No issues assigned to you yet</div>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Title</th>
                  <th>Priority</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {data.my_assigned_issues.map((row) => (
                  <tr key={row.issue_id}>
                    <td>
                      <Link to={`/issues/${row.issue_id}`}>{row.issue_id}</Link>
                    </td>
                    <td className="title-cell">{row.title}</td>
                    <td>
                      <PriorityBadge code={row.priority} />
                    </td>
                    <td>
                      <StatusBadge status={row.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  )
}

/* ------------------------------------------------------------------ */
/* TESTER: the issues they reported                                    */
/* ------------------------------------------------------------------ */

function TesterDashboard({ data }) {
  return (
    <>
      <div className="stat-grid">
        <SummaryCard label="Reported Issues" value={data.reported_issues} tone="Total" />
        <SummaryCard label="Testing" value={data.by_status.Testing || 0} tone="Testing" />
        <SummaryCard label="Resolved" value={data.by_status.Resolved || 0} tone="Resolved" />
        <SummaryCard label="Closed" value={data.by_status.Closed || 0} tone="Closed" />
      </div>

      <div className="card">
        <h2 className="card-title">Recent Reported Issues</h2>
        {data.recent_reported_issues.length === 0 ? (
          <div className="empty-state">You have not reported any issues yet</div>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Title</th>
                  <th>Severity</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_reported_issues.map((row) => (
                  <tr key={row.issue_id}>
                    <td>
                      <Link to={`/issues/${row.issue_id}`}>{row.issue_id}</Link>
                    </td>
                    <td className="title-cell">{row.title}</td>
                    <td>{row.severity}</td>
                    <td>
                      <StatusBadge status={row.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  )
}


