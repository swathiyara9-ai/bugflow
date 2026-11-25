/*
 * Dashboard (/dashboard) — Phase 4.2 role-specific dashboards & M3.4 Admin Analytics.
 * Calls GET /dashboard/summary/ and (for ADMIN) GET /dashboard/analytics/.
 * Renders SummaryCard row (Total / Open / Resolved), Status Pie chart, Severity Bar
 * chart, and Monthly Defect Trend Line chart.
 * Uses server data dynamically — categories are never hard-coded in React.
 * Loading, error, and empty states are handled throughout.
 */

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { PriorityBadge, StatusBadge } from '../components/Badges'
import { DonutChart, LineChart, SeverityBarChart, StatusPieChart } from '../components/Charts'
import SummaryCard from '../components/SummaryCard'

const STATUSES = ['Open', 'In Progress', 'Testing', 'Resolved', 'Closed']

// The shared "Issues by Status" donut (PM), total in the middle.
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
/* ADMIN: SummaryCards + 3 Charts (Pie, Bar, Line) + 2 Recent Tables  */
/* ------------------------------------------------------------------ */

function AdminDashboard({ data }) {
  const [analytics, setAnalytics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    api
      .get('/dashboard/analytics/')
      .then((res) => {
        if (alive) setAnalytics(res.data)
      })
      .catch((err) => {
        if (alive) setError(apiErrorMessage(err, 'Could not load analytics.'))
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
      <div className="center-note" style={{ padding: '2rem' }}>
        Loading dashboard analytics…
      </div>
    )
  }

  if (error) {
    return <div className="alert alert-error">{error}</div>
  }

  if (!analytics) return null

  // Derive chart data dynamically from server response (never hard-coded categories)
  const statusPieData = Object.entries(analytics.by_status || {}).map(([name, value]) => ({
    name,
    value,
  }))

  const severityBarData = Object.entries(analytics.by_severity || {}).map(([name, count]) => ({
    name,
    count,
  }))

  const createdRows = analytics.trends?.created_per_month || []
  const resolvedRows = analytics.trends?.resolved_per_month || []
  const resolvedMap = resolvedRows.reduce((acc, row) => {
    acc[row.month] = row.count
    return acc
  }, {})

  const trendsLineData = createdRows.map((row) => ({
    month: row.month,
    created: row.count,
    resolved: resolvedMap[row.month] !== undefined ? resolvedMap[row.month] : 0,
  }))

  return (
    <>
      <div className="stat-grid">
        <SummaryCard label="Total Issues" value={analytics.total_issues} tone="Total" />
        <SummaryCard
          label="Open Issues"
          value={analytics.total_open}
          to="/issues?status=Open"
          tone="Open"
        />
        <SummaryCard
          label="Resolved Issues"
          value={analytics.total_resolved}
          to="/issues?status=Resolved"
          tone="Resolved"
        />
      </div>

      <div className="two-col" style={{ marginTop: '1.5rem' }}>
        <div className="card">
          <h2 className="card-title">Issue Status Distribution</h2>
          <StatusPieChart data={statusPieData} />
        </div>

        <div className="card">
          <h2 className="card-title">Issues by Severity</h2>
          <SeverityBarChart data={severityBarData} />
        </div>
      </div>

      <div className="card" style={{ marginTop: '1.5rem' }}>
        <h2 className="card-title">Monthly Defect Trends (Last 12 Months)</h2>
        <LineChart data={trendsLineData} />
      </div>

      <div className="two-col" style={{ marginTop: '1.5rem' }}>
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
