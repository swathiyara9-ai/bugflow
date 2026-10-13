/*
 * Reports (/reports, ADMIN + PM) — Phase 4.4 "Issue Summary Report".
 * GET /api/reports/issue-summary/ gives {total, by_type, by_status, rows}
 * where rows are the 50 NEWEST matching issues (Phase 4.1 API).
 *   - "Issues by Type" donut and "Issues by Status" bar chart (recharts)
 *   - project filter: ADMIN picks from all /projects/; a PM only from the
 *     projects in their dashboard's project_overview (the API would return
 *     an empty result for projects they do not manage anyway)
 *   - "Export CSV" downloads through the API client as a blob, because the
 *     endpoint needs the Authorization header (a plain link would 401) and
 *     saves the file under the filename from Content-Disposition.
 * No PDF export (out of scope for Milestone 1).
 */

import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { PriorityBadge, StatusBadge } from '../components/Badges'
import { CountBarChart, DonutChart } from '../components/Charts'

const STATUSES = ['Open', 'In Progress', 'Testing', 'Resolved', 'Closed']

export default function Reports() {
  const { user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const project = searchParams.get('project') || ''

  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [projectOptions, setProjectOptions] = useState([])
  const [exporting, setExporting] = useState(false)
  const [exportError, setExportError] = useState('')

  // Project filter options: ADMIN sees every project, a PM only theirs.
  useEffect(() => {
    let alive = true
    async function loadOptions() {
      try {
        if (user.role === 'PROJECT_MANAGER') {
          const res = await api.get('/dashboard/summary/')
          if (alive) {
            setProjectOptions(
              (res.data.project_overview || []).map((row) => ({
                id: row.project_id,
                name: row.project_name,
              })),
            )
          }
        } else {
          // Page 1 is enough here: the dataset has 8 projects (< 20 per page).
          const res = await api.get('/projects/')
          if (alive) {
            setProjectOptions(
              res.data.results.map((row) => ({ id: row.project_id, name: row.project_name })),
            )
          }
        }
      } catch {
        // The filter stays empty; the report itself still loads.
      }
    }
    loadOptions()
    return () => {
      alive = false
    }
  }, [user.role])

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const params = project ? { project } : {}
      const res = await api.get('/reports/issue-summary/', { params })
      setReport(res.data)
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not load the report.'))
    } finally {
      setLoading(false)
    }
  }, [project])

  useEffect(() => {
    load()
  }, [load])

  function changeProject(value) {
    const params = new URLSearchParams(searchParams)
    if (value) params.set('project', value)
    else params.delete('project')
    setSearchParams(params)
  }

  // Download the CSV through the API client (it attaches the JWT).
  async function exportCsv() {
    setExporting(true)
    setExportError('')
    try {
      const params = project ? { project } : {}
      const res = await api.get('/reports/issue-summary/export/', {
        params,
        responseType: 'blob',
      })
      // The backend sends Content-Disposition: attachment; filename="..."
      const disposition = res.headers['content-disposition'] || ''
      const match = disposition.match(/filename="?([^";]+)"?/)
      const filename = match ? match[1] : 'bugflow-issue-summary.csv'
      const url = URL.createObjectURL(res.data)
      const link = document.createElement('a')
      link.href = url
      link.download = filename
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(url)
    } catch (err) {
      setExportError(apiErrorMessage(err, 'Could not export the CSV.'))
    } finally {
      setExporting(false)
    }
  }

  const typeData = report
    ? Object.entries(report.by_type).map(([name, value]) => ({ name, value }))
    : []
  const statusData = report
    ? STATUSES.map((name) => ({ name, count: report.by_status[name] || 0 }))
    : []
  const rows = report ? report.rows : []

  return (
    <div className="page">
      <div className="page-head">
        <h1>Issue Summary Report</h1>
        <div className="report-controls">
          <select
            aria-label="Filter by project"
            value={project}
            onChange={(e) => changeProject(e.target.value)}
          >
            <option value="">All Projects</option>
            {projectOptions.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn btn-primary btn-auto"
            onClick={exportCsv}
            disabled={exporting || !report}
          >
            {exporting ? 'Exporting…' : 'Export CSV'}
          </button>
        </div>
      </div>

      {exportError && <div className="alert alert-error">{exportError}</div>}
      {loading && <div className="center-note">Loading…</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {!loading && !error && report && (
        <>
          <div className="two-col">
            <div className="card">
              <h2 className="card-title">Issues by Type</h2>
              <DonutChart data={typeData} total={report.total} />
            </div>
            <div className="card">
              <h2 className="card-title">Issues by Status</h2>
              <CountBarChart data={statusData} />
            </div>
          </div>

          <div className="card">
            <div className="card-head">
              <h2 className="card-title">Details</h2>
              <span className="muted">
                Showing the 50 newest of {report.total} issues; export for all
              </span>
            </div>
            {rows.length === 0 ? (
              <div className="empty-state">No issues found</div>
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Title</th>
                      <th>Type</th>
                      <th>Priority</th>
                      <th>Status</th>
                      <th>Assigned To</th>
                      <th>Created</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr key={row.issue_id}>
                        <td>{row.issue_id}</td>
                        <td className="title-cell">{row.title}</td>
                        <td>{row.issue_type}</td>
                        <td>
                          <PriorityBadge code={row.priority} />
                        </td>
                        <td>
                          <StatusBadge status={row.status} />
                        </td>
                        <td>{row.assigned_to_name || '—'}</td>
                        <td>{row.created_date}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
