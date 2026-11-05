/*
 * Sprint Detail (/sprints/:id).
 *
 * Header: name, status badge, dates, goal.
 * Summary cards: Total / Completed / In Progress / Remaining.
 * Buttons: Start Sprint, Complete Sprint (ADMIN, PM); Edit (non-COMPLETED).
 * Tabs: Sprint Board and Sprint Details.
 * Board: three server-provided columns (To Do, In Progress, Done) with cards.
 * Card status control offers the next status for that user via
 * POST /api/issues/{id}/status/, then refreshes board + summary.
 * COMPLETED sprint = read-only (no controls).
 * ADMIN + PM get a left Backlog panel for the sprint's project with search
 * and "Add to Sprint" buttons; "Remove from sprint" on cards of non-COMPLETED.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { PriorityBadge, SeverityBadge, StatusBadge, TypeBadge } from '../components/Badges'
/* Status-transition helpers have been moved to the backend.
 * The UI now uses GET /issues/{id}/transitions() via the api client.
 */
import Modal from '../components/Modal'

const COLUMNS = [
  { key: 'todo', label: 'To Do' },
  { key: 'in_progress', label: 'In Progress' },
  { key: 'done', label: 'Done' },
]
// Status control for ONE board card.
// GET /issues/<id>/transitions/ tells us which next statuses this user may pick,
// so the workflow rules live in one place only: the backend.
function CardStatusControl({ issueId, status, onChanged }) {
  const [allowed, setAllowed] = useState([])
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    let ignore = false
    api
      .get(`/issues/${issueId}/transitions/`)
      .then((res) => { if (!ignore) setAllowed(res.data.allowed ?? []) })
      .catch(() => { if (!ignore) setAllowed([]) })
    return () => { ignore = true }
  }, [issueId, status])

  const move = async (nextStatus) => {
    if (!nextStatus) return
    setBusy(true)
    setMessage('')
    try {
      await api.post(`/issues/${issueId}/status/`, { status: nextStatus })
      await onChanged()
    } catch (err) {
      setMessage(apiErrorMessage(err, 'Could not change status.'))
    } finally {
      setBusy(false)
    }
  }

  if (allowed.length === 0 && !message) return null
  return (
    <div className="board-card-status">
      {allowed.length > 0 && (
        <select value="" disabled={busy} onChange={(e) => move(e.target.value)}>
          <option value="">Move to...</option>
          {allowed.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      )}
      {message && <div className="alert alert-error">{message}</div>}
    </div>
  )
}
export default function SprintDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()

  const isManage = user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER'
  const isReadOnly = user.role !== 'ADMIN' && user.role !== 'PROJECT_MANAGER'

  const [sprint, setSprint] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [board, setBoard] = useState({ todo: [], in_progress: [], done: [] })
  const [boardLoading, setBoardLoading] = useState(true)

  const [tab, setTab] = useState('Board')

  const [showEdit, setShowEdit] = useState(false)
  const [editName, setEditName] = useState('')
  const [editGoal, setEditGoal] = useState('')
  const [editStart, setEditStart] = useState('')
  const [editEnd, setEditEnd] = useState('')
  const [editBusy, setEditBusy] = useState(false)
  const [editError, setEditError] = useState('')

  const [confirmComplete, setConfirmComplete] = useState(false)
  const [completeBusy, setCompleteBusy] = useState(false)

  const [startBusy, setStartBusy] = useState(false)

  const [backlog, setBacklog] = useState([])
  const [backlogLoading, setBacklogLoading] = useState(false)
  const [backlogSearch, setBacklogSearch] = useState('')
  const [selectedIssueIds, setSelectedIssueIds] = useState(new Set())
  const [assignBusy, setAssignBusy] = useState(false)
  const [assignError, setAssignError] = useState('')

  const sprintRequestSeq = useRef(0)
  const boardRequestSeq = useRef(0)

  const loadSprint = useCallback(async () => {
    const seq = ++sprintRequestSeq.current
    setLoading(true)
    setError('')
    try {
      const res = await api.get(`/sprints/${id}/`)
      if (seq !== sprintRequestSeq.current) return
      setSprint(res.data)
    } catch (err) {
      if (seq !== sprintRequestSeq.current) return
      setError(apiErrorMessage(err, 'Could not load sprint.'))
    } finally {
      if (seq === sprintRequestSeq.current) setLoading(false)
    }
  }, [id])

  const loadBoard = useCallback(async () => {
    const seq = ++boardRequestSeq.current
    setBoardLoading(true)
    try {
      const res = await api.get(`/sprints/${id}/board/`)
      if (seq !== boardRequestSeq.current) return
      const data = res.data
      const cols = data.columns ?? data
      setBoard({
        todo: cols.todo ?? [],
        in_progress: cols.in_progress ?? [],
        done: cols.done ?? [],
      })
    } catch (err) {
      if (seq !== boardRequestSeq.current) return
      setError(apiErrorMessage(err, 'Could not load board.'))
    } finally {
      if (seq === boardRequestSeq.current) setBoardLoading(false)
    }
  }, [id])

  const loadBacklog = useCallback(async () => {
    if (!isManage || !sprint) return
    setBacklogLoading(true)
    try {
      const params = new URLSearchParams({ project: sprint.project })
      if (backlogSearch) params.set('search', backlogSearch)
      const res = await api.get(`/backlog/?${params.toString()}`)
      const data = res.data
      const issues = Array.isArray(data) ? data : data.results ?? data
      setBacklog(issues.filter((i) => !i.sprint || i.sprint !== id))
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not load backlog.'))
    } finally {
      setBacklogLoading(false)
    }
  }, [isManage, sprint, id, backlogSearch])
  const refreshAll = async () => {
    await loadBoard()
    await loadSprint()
  }

  useEffect(() => {
    loadSprint()
    loadBoard()
  }, [loadSprint, loadBoard])

  useEffect(() => {
    if (isManage && sprint) loadBacklog()
  }, [isManage, sprint, loadBacklog, backlogSearch])

  const statusColor = (status) => {
    const map = {
      Open: '#f97316',
      'In Progress': '#2563eb',
      Testing: '#8b5cf6',
      Resolved: '#22c55e',
      Closed: '#9ca3af',
    }
    return map[status] || '#6b7280'
  }

  const formatDate = (value) => {
    if (!value) return '—'
    const d = new Date(value)
    if (isNaN(d.getTime())) return value
    return d.toLocaleDateString('en-GB', {
      day: '2-digit', month: 'short', year: 'numeric',
    })
  }





  const handleStart = async () => {
    setStartBusy(true)
    try {
      await api.post(`/sprints/${id}/start/`)
      await loadSprint()
      await loadBoard()
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not start sprint.'))
    } finally {
      setStartBusy(false)
    }
  }

  const handleComplete = async () => {
    setCompleteBusy(true)
    try {
      await api.post(`/sprints/${id}/complete/`)
      await loadSprint()
      await loadBoard()
      setConfirmComplete(false)
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not complete sprint.'))
    } finally {
      setCompleteBusy(false)
    }
  }

  const handleEditSubmit = async (e) => {
    e.preventDefault()
    setEditError('')
    setEditBusy(true)
    try {
      await api.patch(`/sprints/${id}/`, {
        sprint_name: editName,
        goal: editGoal,
        start_date: editStart,
        end_date: editEnd,
      })
      setShowEdit(false)
      await loadSprint()
    } catch (err) {
      setEditError(apiErrorMessage(err, 'Could not update sprint.'))
    } finally {
      setEditBusy(false)
    }
  }

  const handleAddToSprint = async () => {
    const ids = Array.from(selectedIssueIds)
    if (ids.length === 0) return
    setAssignBusy(true)
    setAssignError('')
    try {
      await api.post(`/sprints/${id}/assign-issues/`, { issue_ids: ids })
      setSelectedIssueIds(new Set())
      await loadSprint()
      await loadBoard()
      await loadBacklog()
    } catch (err) {
      setAssignError(apiErrorMessage(err, 'Could not assign issues.'))
    } finally {
      setAssignBusy(false)
    }
  }

  const handleRemoveFromSprint = async (issueId) => {
    if (!window.confirm('Remove this issue from the sprint?')) return
    try {
      await api.post(`/sprints/${id}/remove-issues/`, { issue_ids: [issueId] })
      await loadSprint()
      await loadBoard()
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not remove issue.'))
    }
  }

  const unfinishedCount = sprint?.summary
    ? sprint.summary.total - sprint.summary.completed
    : 0

  if (loading) {
    return <div className="page center-screen">Loading sprint…</div>
  }


  if (error) {
    return (
      <div className="page center-screen">
        <div className="alert alert-error">{error}</div>
        <button
          className="btn btn-secondary btn-auto"
          onClick={() => {
            setError('')
            loadSprint()
          }}
        >
          Retry
        </button>
      </div>
    )
  }


  const statusLabel = {
    PLANNED: 'Planned',
    ACTIVE: 'Active',
    COMPLETED: 'Completed',
  }[sprint.status] || sprint.status

  const canEditSprint = isManage && sprint.status !== 'COMPLETED'
  const canStartSprint = isManage && sprint.status === 'PLANNED'
  const canCompleteSprint = isManage && sprint.status === 'ACTIVE'
  const isCompleted = sprint.status === 'COMPLETED'

  return (
    <div className="page sprint-detail">
      <div className="page-head">
        <div className="sprint-header">
          <h1>{sprint.sprint_name}</h1>
          <span className="muted">#{sprint.sprint_id}</span>
        </div>
        <div className="sprint-meta">
          <StatusBadge status={sprint.status} />
          <span className="muted">{sprint.start_date} → {sprint.end_date}</span>
          {sprint.goal && <span className="muted">· Goal: {sprint.goal}</span>}
        </div>
      </div>

      {/* Summary cards */}
      <div className="summary-row">
        <div className="stat-card">
          <div className="stat-value">{sprint.summary?.total ?? 0}</div>
          <div className="stat-label">Total</div>
        </div>
        <div className="stat-card">
          <div className="stat-value" style={{ color: '#22c55e' }}>
            {sprint.summary?.completed ?? 0}
          </div>
          <div className="stat-label">Completed</div>
        </div>
        <div className="stat-card">
          <div className="stat-value" style={{ color: '#2563eb' }}>
            {sprint.summary?.in_progress ?? 0}
          </div>
          <div className="stat-label">In Progress</div>
        </div>
        <div className="stat-card">
          <div className="stat-value" style={{ color: '#f97316' }}>
            {sprint.summary?.remaining ?? 0}
          </div>
          <div className="stat-label">Remaining</div>
        </div>
      </div>

      {/* Action buttons */}
      <div className="action-bar">
        {canStartSprint && (
          <button
            type="button"
            className="btn btn-primary"
            disabled={startBusy}
            onClick={handleStart}
          >
            {startBusy ? 'Starting…' : 'Start Sprint'}
          </button>
        )}
        {canCompleteSprint && (
          <button
            type="button"
            className="btn btn-primary"
            disabled={completeBusy}
            onClick={() => setConfirmComplete(true)}
          >
            {completeBusy ? 'Completing…' : 'Complete Sprint'}
          </button>
        )}
        {canEditSprint && (
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setEditName(sprint.sprint_name)
              setEditGoal(sprint.goal)
              setEditStart(sprint.start_date)
              setEditEnd(sprint.end_date)
              setEditError('')
              setShowEdit(true)
            }}
          >
            Edit
          </button>
        )}
        {!isManage && (
          <span className="muted">Read-only view</span>
        )}
      </div>

      {/* Confirm complete dialog */}
      {confirmComplete && (
        <Modal
          title="Complete Sprint"
          onClose={() => setConfirmComplete(false)}
        >
          <div className="modal-body">
            <p>
              Completing will move {unfinishedCount} unfinished issue(s) back to
              the backlog. This cannot be undone.
            </p>
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-secondary btn-auto"
                onClick={() => setConfirmComplete(false)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-danger btn-auto"
                disabled={completeBusy}
                onClick={handleComplete}
              >
                {completeBusy ? 'Completing…' : 'Yes, Complete'}
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Tabs */}
      <div className="tabs">
        <button
          className={tab === 'Board' ? 'tab-active' : ''}
          onClick={() => setTab('Board')}
        >
          Sprint Board
        </button>
        <button
          className={tab === 'Details' ? 'tab-active' : ''}
          onClick={() => setTab('Details')}
        >
          Sprint Details
        </button>
      </div>

      {tab === 'Board' && (
        <div className="board-layout">
          {/* Backlog panel (ADMIN, PM) */}
          {isManage && (
            <aside className="backlog-panel">
              <h3>Backlog — {sprint.project_name}</h3>
              <div className="form-row">
                <input
                  type="text"
                  value={backlogSearch}
                  placeholder="Search issues…"
                  onChange={(e) => setBacklogSearch(e.target.value)}
                />
              </div>
              {backlogLoading && <div className="muted">Loading…</div>}
              {!backlogLoading && backlog.length === 0 && (
                <p className="muted">No backlog issues for this project.</p>
              )}
              {!backlogLoading && backlog.length > 0 && (
                <table className="backlog-table">
                  <thead>
                    <tr>
                      <th style={{ width: '30px' }}></th>
                      <th>ID</th>
                      <th>Title</th>
                      <th>Type</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {backlog.map((i) => (
                      <tr key={i.issue_id}>
                        <td>
                          <input
                            type="checkbox"
                            checked={selectedIssueIds.has(i.issue_id)}
                            onChange={() => {
                              const next = new Set(selectedIssueIds)
                              if (next.has(i.issue_id)) next.delete(i.issue_id)
                              else next.add(i.issue_id)
                              setSelectedIssueIds(next)
                            }}
                          />
                        </td>
                        <td>{i.issue_id}</td>
                        <td>{i.title}</td>
                        <td>{i.issue_type}</td>
                        <td>{i.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
              {!backlogLoading && selectedIssueIds.size > 0 && (
                <div className="modal-actions">
                  <span className="muted">{selectedIssueIds.size} selected</span>
                  <button
                    type="button"
                    className="btn btn-primary btn-auto"
                    disabled={assignBusy}
                    onClick={handleAddToSprint}
                  >
                    {assignBusy ? 'Adding…' : 'Add to Sprint'}
                  </button>
                </div>
              )}
              {assignError && <div className="alert alert-error">{assignError}</div>}
            </aside>
          )}

          <div className="board-main">
            <div className="board-columns">
              {COLUMNS.map((col) => {
                const cards = board[col.key] ?? []
                return (
                  <div key={col.key} className="board-column">
                    <div className="board-column-header">
                      <span className="board-column-title">{col.label}</span>
                      <span className="board-column-count">({cards.length})</span>
                    </div>
                    <div className="board-column-cards">
                      {cards.map((card) => (
                        <div
                          key={card.issue_id}
                          className="board-card"
                        >
                          <div className="board-card-id">{card.issue_id}</div>
                          <div className="board-card-title">{card.title}</div>
                          <div className="board-card-badges">
                            <TypeBadge value={card.issue_type} />
                            <SeverityBadge value={card.severity} />
                            <PriorityBadge code={card.priority} />
                          </div>
                          <div className="board-card-meta">
                            <span>{card.assigned_to_name || 'Unassigned'}</span>
                            <span className="muted">{formatDate(card.updated_date || card.created_date)}</span>
                          </div>
                          {!isCompleted && (
                            <CardStatusControl
                              issueId={card.issue_id}
                              status={card.status}
                              onChanged={refreshAll}
                            />
                          )}
                          {isManage && !isCompleted && (
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => handleRemoveFromSprint(card.issue_id)}
                              title="Remove from sprint"
                            >
                              Remove
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        </div>

      )}

      {tab === 'Details' && (
        <div className="card">
          <p>Sprint details view. Use the board to manage issues.</p>
        </div>
      )}

      {/* Edit sprint modal */}
      {showEdit && (
        <Modal
          title="Edit Sprint"
          onClose={() => {
            setShowEdit(false)
            setEditError('')
          }}
        >
          <form className="modal-body" onSubmit={handleEditSubmit}>
            <div className="form-row">
              <label>Sprint name</label>
              <input
                type="text"
                value={editName}
                onChange={(e) => setEditName(e.target.value)}
              />
            </div>
            <div className="form-row">
              <label>Goal</label>
              <textarea
                value={editGoal}
                onChange={(e) => setEditGoal(e.target.value)}
                rows={3}
              />
            </div>
            <div className="form-row two-up">
              <div>
                <label>Start date</label>
                <input
                  type="date"
                  value={editStart}
                  onChange={(e) => setEditStart(e.target.value)}
                />
              </div>
              <div>
                <label>End date</label>
                <input
                  type="date"
                  value={editEnd}
                  onChange={(e) => setEditEnd(e.target.value)}
                />
              </div>
            </div>
            {editError && <div className="alert alert-error">{editError}</div>}
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-secondary btn-auto"
                onClick={() => {
                  setShowEdit(false)
                  setEditError('')
                }}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="btn btn-primary btn-auto"
                disabled={editBusy}
              >
                {editBusy ? 'Saving…' : 'Save'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}