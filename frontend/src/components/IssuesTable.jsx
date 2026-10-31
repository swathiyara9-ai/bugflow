/*
 * IssuesTable — the ONE reusable issues table (Phase 4.3).
 * Used by:
 *   /issues            showFilterBar + showSearch (search box + project /
 *                      type / status / priority filters + Clear link)
 *   /my-issues         fixedFilters={{ assigned_to: 'me' }}, status tabs, search
 *   /reported-issues   fixedFilters={{ created_by: 'me' }}
 *   /my-tests          fixedFilters={{ status: 'Testing' }}
 *
 * page, search, project, issue_type, status and priority live in the URL
 * query string, so a refresh keeps the view; changing any filter resets to
 * page 1. Data comes from GET /issues/ (Phase 4.1 backend filters, server-side
 * pagination). The search box is debounced (~400 ms) and a request counter
 * makes sure a stale response never overwrites a newer one.
 * Actions (View / Edit / Delete) keep the prd.md section 5 role rules; the
 * API still enforces them for real.
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { PriorityBadge, SeverityBadge, StatusBadge, TypeBadge } from './Badges'
import Modal from './Modal'
import { ISSUE_TYPES, PRIORITIES, SEVERITIES } from '../lib/issueOptions'

function formatDate(value) {
  if (!value) return '—'
  const d = new Date(value)
  if (isNaN(d.getTime())) return value
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
}


export default function IssuesTable({
  fixedFilters = {},
  showFilterBar = false,
  showSearch = false,
  statusTabs = null, // e.g. ['All', 'Open', 'In Progress', 'Resolved']
}) {
  const { user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()

  // --- values that live in the URL (a refresh keeps them) ---
  const page = parseInt(searchParams.get('page') || '1', 10)
  const urlSearch = searchParams.get('search') || ''
  const project = searchParams.get('project') || ''
  const issueType = searchParams.get('issue_type') || ''
  const status = searchParams.get('status') || ''
  const priority = searchParams.get('priority') || ''
const severity = searchParams.get('severity') || ''
const module = searchParams.get('module') || ''

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [searchText, setSearchText] = useState(urlSearch)

  // Filter-bar dropdown options (only fetched on /issues).
  const [projectOptions, setProjectOptions] = useState([])
  const [statusOptions, setStatusOptions] = useState([])

  // Delete confirmation modal (ADMIN, PM)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [deleteBusy, setDeleteBusy] = useState(false)
  const [deleteError, setDeleteError] = useState('')

  // Which request is the newest: a stale response may never update the screen.
  const requestSeq = useRef(0)

  // Debounce: wait ~400 ms after the last keystroke, then move the text into
  // the URL (that triggers the fetch) and reset to page 1.
  useEffect(() => {
    if (searchText === urlSearch) return undefined
    const timer = setTimeout(() => {
      const params = new URLSearchParams(searchParams)
      if (searchText) params.set('search', searchText)
      else params.delete('search')
      params.delete('page')
      setSearchParams(params)
    }, 400)
    return () => clearTimeout(timer)
    // Only the box text drives the timer; the URL is written, not read.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchText])

  // Change filters or the page in the URL. A FILTER/search change resets to
  // page 1 — UNLESS the change is a page click itself. The old code deleted
  // ?page= on every call, including Next/Previous clicks, so the page never
  // stuck (that was the bug: the Next click's ?page=2 was wiped immediately).
  function updateParams(changes) {
    const params = new URLSearchParams(searchParams)
    const isPageChange = Object.keys(changes).length === 1 && 'page' in changes
    Object.entries(changes).forEach(([key, value]) => {
      if (value) params.set(key, value)
      else params.delete(key)
    })
    if (!isPageChange) params.delete('page')
    setSearchParams(params)
  }

  // fixedFilters is often an inline object; serialise it so `load` stays
  // stable and the effect below does not fire on every render.
  const fixedKey = JSON.stringify(fixedFilters)

  const load = useCallback(async () => {
    const seq = ++requestSeq.current
    setLoading(true)
    setError('')
    try {
      const params = { page, ...fixedFilters }
      if (urlSearch) params.search = urlSearch
      if (project) params.project = project
      if (issueType) params.issue_type = issueType
      if (status) params.status = status
      if (priority) params.priority = priority
      if (severity) params.severity = severity
      if (module) params.module = module
      const res = await api.get('/issues/', { params })
      if (seq !== requestSeq.current) return // stale: a newer request is running
      setData(res.data)
    } catch (err) {
      if (seq !== requestSeq.current) return
      setError(apiErrorMessage(err, 'Could not load issues.'))
    } finally {
      if (seq === requestSeq.current) setLoading(false)
    }
  }, [page, urlSearch, project, issueType, status, priority, fixedKey]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    load()
  }, [load])

  // Dropdown options for the /issues filter bar (one fetch each).
  useEffect(() => {
    if (!showFilterBar) return undefined
    let alive = true
    async function loadOptions() {
      try {
        const [projRes, wfRes] = await Promise.all([
          api.get('/projects/'),
          api.get('/workflow-states/'),
        ])
        if (!alive) return
        setProjectOptions(projRes.data.results)
        setStatusOptions(wfRes.data.results)
      } catch {
        // The selects stay empty; the table itself still works.
      }
    }
    loadOptions()
    return () => {
      alive = false
    }
  }, [showFilterBar])

  const results = data ? data.results : []
  const count = data ? data.count : 0
  const from = count === 0 ? 0 : (page - 1) * 20 + 1
  const to = count === 0 ? 0 : Math.min(page * 20, count)

  // Who may edit / delete (mirrors prd.md section 5). API still enforces it.
  const isAdminOrPM = user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER'
  function canEditRow(issue) {
    return isAdminOrPM || (user.role === 'TESTER' && issue.created_by === user.user_id)
  }

  async function confirmDelete() {
    if (!deleteTarget) return
    setDeleteBusy(true)
    setDeleteError('')
    try {
      await api.delete(`/issues/${deleteTarget.issue_id}/`)
      setDeleteTarget(null)
      // If that was the last row on this page, step back to page 1.
      if (page > 1 && count === (page - 1) * 20 + 1) {
        updateParams({}) // empty change still resets page -> reloads
      } else {
        load()
      }
    } catch (err) {
      setDeleteError(apiErrorMessage(err, 'Could not delete this issue.'))
    } finally {
      setDeleteBusy(false)
    }
  }

  function clearFilters() {
    setSearchText('')
    const params = new URLSearchParams(searchParams)
    ;['search', 'project', 'issue_type', 'status', 'priority', 'severity', 'module', 'page'].forEach((key) =>
      params.delete(key),
    )
    setSearchParams(params)
  }

  return (
    <div className="issues-table">
      {/* Tabs (My Issues: All / Open / In Progress / Resolved) */}
      {statusTabs && (
        <div className="tabs">
          {statusTabs.map((tab) => {
            const tabStatus = tab === 'All' ? '' : tab
            return (
              <button
                key={tab}
                type="button"
                className={`tab${status === tabStatus ? ' active' : ''}`}
                onClick={() => updateParams({ status: tabStatus })}
              >
                {tab}
              </button>
            )
          })}
        </div>
      )}

      {/* Search box + exact filters (only on /issues) */}
      {(showSearch || showFilterBar) && (
        <div className="filter-bar">
          {showSearch && (
            <input
              type="text"
              className="search-input"
              placeholder="Search by title or ID"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              aria-label="Search by title or ID"
            />
          )}
          {showFilterBar && (
            <>
              <select
                aria-label="Filter by project"
                value={project}
                onChange={(e) => updateParams({ project: e.target.value })}
              >
                <option value="">All Projects</option>
                {projectOptions.map((p) => (
                  <option key={p.project_id} value={p.project_id}>
                    {p.project_name}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter by type"
                value={issueType}
                onChange={(e) => updateParams({ issue_type: e.target.value })}
              >
                <option value="">All Types</option>
                {ISSUE_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter by status"
                value={status}
                onChange={(e) => updateParams({ status: e.target.value })}
              >
                <option value="">All Statuses</option>
                {statusOptions.map((s) => (
                  <option key={s.state_id} value={s.state_name}>
                    {s.state_name}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter by priority"
                value={priority}
                onChange={(e) => updateParams({ priority: e.target.value })}
              >
                <option value="">All Priorities</option>
                {PRIORITIES.map((p) => (
                  <option key={p.value} value={p.value}>
                    {p.label}
                  </option>
                ))}
              </select>
            </>
          )}
          <button type="button" className="filter-clear" onClick={clearFilters}>
            Clear
          </button>
        </div>
      )}

      {loading && <div className="center-note">Loading…</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {!loading && !error && results.length === 0 && (
        <div className="empty-state">No issues found</div>
      )}

      {!loading && !error && results.length > 0 && (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th className="nowrap">ID</th>
                  <th>Title</th>
                  <th>Type</th>
                  <th>Severity</th>
                  <th>Priority</th>
                  <th>Module</th>
                  <th>Status</th>
                  <th>Assigned To</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {results.map((issue) => (
                  <tr key={issue.issue_id}>
                    <td className="nowrap">
                      <Link to={`/issues/${issue.issue_id}`}>{issue.issue_id}</Link>
                    </td>
                    <td className="title-cell">
                      <div>{issue.title}</div>
                      {issue.project_name && (
                        <div className="muted" style={{ fontSize: 12 }}>
                          {issue.project_name}
                        </div>
                      )}
                    </td>
                    <td>{issue.issue_type}</td>
                    <td>{issue.severity ? <SeverityBadge value={issue.severity} /> : '—'}</td>
                    <td>
                      <PriorityBadge code={issue.priority} />
                    </td>
                    <td>{issue.module || issue.component || '—'}</td>
                    <td>
                      <StatusBadge status={issue.status} />
                    </td>
                    <td>{issue.assigned_to_name || '—'}</td>
                    <td>{formatDate(issue.created_date)}</td>
                    <td>
                      <div className="actions">
                      <Link className="btn btn-sm" to={`/issues/${issue.issue_id}`} title="View">
                        View
                      </Link>
                      {canEditRow(issue) && (
                        <Link
                          className="btn btn-sm"
                          to={`/issues/${issue.issue_id}/edit`}
                          title="Edit"
                        >
                          Edit
                        </Link>
                      )}
                      {isAdminOrPM && (
                        <button
                          type="button"
                          className="btn btn-sm btn-danger"
                          title="Delete"
                          onClick={() => {
                            setDeleteError('')
                            setDeleteTarget(issue)
                          }}
                        >
                          Delete
                        </button>
                      )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pager">
            <span>
              Showing {from}–{to} of {count} issues
            </span>
            <div className="pager-buttons">
              <button
                className="btn btn-sm"
                disabled={!data.previous}
                onClick={() => updateParams({ page: String(page - 1) })}
              >
                Previous
              </button>
              <button
                className="btn btn-sm"
                disabled={!data.next}
                onClick={() => updateParams({ page: String(page + 1) })}
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}

      {/* Delete confirmation modal: shows the issue ID and title. */}
      {deleteTarget && (
        <Modal
          title="Delete Issue"
          onClose={() => {
            setDeleteTarget(null)
            setDeleteError('')
          }}
        >
          <div className="modal-body">
            <p>Are you sure you want to delete this issue?</p>
            <p className="delete-summary">
              <strong>{deleteTarget.issue_id}</strong> — {deleteTarget.title}
            </p>
            {deleteError && <div className="alert alert-error">{deleteError}</div>}
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-secondary btn-auto"
                onClick={() => setDeleteTarget(null)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-danger btn-auto"
                onClick={confirmDelete}
                disabled={deleteBusy}
              >
                {deleteBusy ? 'Deleting…' : 'Delete'}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}


