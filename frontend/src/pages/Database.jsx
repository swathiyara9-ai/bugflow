/*
 * Database (/database, ADMIN only) — Phase 4.4, READ-ONLY.
 * Top: a connection card from GET /api/system/status/ — a green
 * "Database Connected Successfully!" banner plus database type, name,
 * username, host, port and "Django application is running on port <port>".
 * The API never returns a password, and this page never asks for one
 * (rules.md section 5).
 * Below: four tabs (Users / Projects / Issues / Workflow States) using the
 * existing paginated APIs (20 per page). Nothing here can change data.
 */

import { useEffect, useState } from 'react'
import api, { apiErrorMessage } from '../api/client'
import { PriorityBadge, StatusBadge } from '../components/Badges'

const TABS = ['Users', 'Projects', 'Issues', 'Workflow States']

export default function Database() {
  const [status, setStatus] = useState(null)
  const [statusError, setStatusError] = useState('')

  const [tab, setTab] = useState('Users')
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // The connection card loads once.
  useEffect(() => {
    let alive = true
    api
      .get('/system/status/')
      .then((res) => {
        if (alive) setStatus(res.data)
      })
      .catch((err) => {
        if (alive) setStatusError(apiErrorMessage(err, 'Could not load the database status.'))
      })
    return () => {
      alive = false
    }
  }, [])

  // Each tab uses its own existing paginated API endpoint.
  useEffect(() => {
    let alive = true
    setLoading(true)
    setError('')
    const endpoints = {
      Users: '/users/',
      Projects: '/projects/',
      Issues: '/issues/',
      'Workflow States': '/workflow-states/',
    }
    api
      .get(endpoints[tab], { params: { page } })
      .then((res) => {
        if (alive) setData(res.data)
      })
      .catch((err) => {
        if (alive) setError(apiErrorMessage(err, 'Could not load this table.'))
      })
      .finally(() => {
        if (alive) setLoading(false)
      })
    return () => {
      alive = false
    }
  }, [tab, page])

  function selectTab(next) {
    setTab(next)
    setPage(1)
  }

  const results = data ? data.results : []
  const count = data ? data.count : 0
  const from = count === 0 ? 0 : (page - 1) * 20 + 1
  const to = count === 0 ? 0 : Math.min(page * 20, count)

  return (
    <div className="page">
      <h1>Database</h1>

      {/* --- Connection card (read-only, never any secret) --- */}
      {statusError && <div className="alert alert-error">{statusError}</div>}
      {status && (
        <div className="card">
          <div className="banner-success">Database Connected Successfully!</div>
          <div className="conn-grid">
            <div className="conn-item">
              <span className="meta-label">Database Type</span>
              {status.database_type}
            </div>
            <div className="conn-item">
              <span className="meta-label">Database Name</span>
              {status.database_name}
            </div>
            <div className="conn-item">
              <span className="meta-label">Username</span>
              {status.database_user}
            </div>
            <div className="conn-item">
              <span className="meta-label">Host</span>
              {status.host}
            </div>
            <div className="conn-item">
              <span className="meta-label">Port</span>
              {status.port}
            </div>
          </div>
          <p className="muted" style={{ marginBottom: 0 }}>
            Django application is running on port {status.application_port}
          </p>
        </div>
      )}

      {/* --- Read-only table tabs --- */}
      <div className="tabs">
        {TABS.map((name) => (
          <button
            key={name}
            type="button"
            className={`tab${tab === name ? ' active' : ''}`}
            onClick={() => selectTab(name)}
          >
            {name}
          </button>
        ))}
      </div>

      {loading && <div className="center-note">Loading…</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {!loading && !error && results.length === 0 && (
        <div className="empty-state">This table is empty</div>
      )}

      {!loading && !error && results.length > 0 && (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  {tab === 'Users' && (
                    <>
                      <th>ID</th>
                      <th>Name</th>
                      <th>Email</th>
                      <th>Role</th>
                      <th>Active</th>
                    </>
                  )}
                  {tab === 'Projects' && (
                    <>
                      <th>ID</th>
                      <th>Name</th>
                      <th>Project Manager</th>
                      <th>Status</th>
                    </>
                  )}
                  {tab === 'Issues' && (
                    <>
                      <th>ID</th>
                      <th>Title</th>
                      <th>Project</th>
                      <th>Priority</th>
                      <th>Status</th>
                    </>
                  )}
                  {tab === 'Workflow States' && (
                    <>
                      <th>ID</th>
                      <th>Name</th>
                      <th>Sequence</th>
                      <th>Terminal</th>
                    </>
                  )}
                </tr>
              </thead>
              <tbody>
                {tab === 'Users' &&
                  results.map((row) => (
                    <tr key={row.user_id}>
                      <td>{row.user_id}</td>
                      <td>{row.display_name}</td>
                      <td>{row.email}</td>
                      <td>{row.role}</td>
                      <td>{row.is_active ? 'Yes' : 'No'}</td>
                    </tr>
                  ))}
                {tab === 'Projects' &&
                  results.map((row) => (
                    <tr key={row.project_id}>
                      <td>{row.project_id}</td>
                      <td>{row.project_name}</td>
                      <td>{row.project_manager_name || '—'}</td>
                      <td>{row.lifecycle_status}</td>
                    </tr>
                  ))}
                {tab === 'Issues' &&
                  results.map((row) => (
                    <tr key={row.issue_id}>
                      <td>{row.issue_id}</td>
                      <td className="title-cell">{row.title}</td>
                      <td>{row.project_name}</td>
                      <td>
                        <PriorityBadge code={row.priority} />
                      </td>
                      <td>
                        <StatusBadge status={row.status} />
                      </td>
                    </tr>
                  ))}
                {tab === 'Workflow States' &&
                  results.map((row) => (
                    <tr key={row.state_id}>
                      <td>{row.state_id}</td>
                      <td>{row.state_name}</td>
                      <td>{row.sequence}</td>
                      <td>{row.terminal ? 'Yes' : 'No'}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>

          <div className="pager">
            <span>
              Showing {from}–{to} of {count}
            </span>
            <div className="pager-buttons">
              <button
                className="btn btn-sm"
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
              >
                Previous
              </button>
              <button
                className="btn btn-sm"
                disabled={!data || !data.next}
                onClick={() => setPage(page + 1)}
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
