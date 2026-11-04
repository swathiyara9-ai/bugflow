/*
 * Issue Details (/issues/:id).
 *
 * Displays the full issue (ID, priority, title, status, project, type, severity,
 * module, environment, business impact, steps to reproduce, assignee, dates),
 * forward-only status updates, assign and delete modals for ADMIN and PM,
 * and tabbed navigation: Details, Comments (n), Attachments (n), Activity History.
 */

import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { PriorityBadge, StatusBadge } from '../components/Badges'
import { priorityMeaning } from '../lib/issueOptions'
import Modal from '../components/Modal'
import CommentsTab from '../components/CommentsTab'
import AttachmentsTab from '../components/AttachmentsTab'
import ActivityTimeline from '../components/ActivityTimeline'

const TABS = ['Details', 'Comments', 'Attachments', 'Activity History']

export default function IssueDetails() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()

  const [issue, setIssue] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [tab, setTab] = useState('Details')

  // Counts for tab labels
  const [commentCount, setCommentCount] = useState(0)
  const [attachmentCount, setAttachmentCount] = useState(0)

  // Status change state
  const [nextStatus, setNextStatus] = useState('')
  const [statusBusy, setStatusBusy] = useState(false)
  const [statusError, setStatusError] = useState('')
  const [nextOptions, setNextOptions] = useState([])

  const loadTransitions = useCallback(async () => {
    try {
      const res = await api.get(`/issues/${id}/transitions/`)
      setNextOptions(res.data.allowed ?? [])
    } catch {
      setNextOptions([])
    }
  }, [id])

  // Assign modal state
  const [showAssign, setShowAssign] = useState(false)
  const [developers, setDevelopers] = useState([])
  const [assignTo, setAssignTo] = useState('')
  const [assignBusy, setAssignBusy] = useState(false)
  const [assignError, setAssignError] = useState('')

  // Delete modal state
  const [showDelete, setShowDelete] = useState(false)
  const [deleteBusy, setDeleteBusy] = useState(false)
  const [deleteError, setDeleteError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.get(`/issues/${id}/`)
      setIssue(res.data)
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not load this issue.'))
    } finally {
      setLoading(false)
    }
  }, [id])

  const loadCounts = useCallback(async () => {
    try {
      const [cRes, aRes] = await Promise.all([
        api.get(`/issues/${id}/comments/`),
        api.get(`/issues/${id}/attachments/`),
      ])
      const cData = cRes.data
      const aData = aRes.data
      setCommentCount(
        Array.isArray(cData) ? cData.length : (cData.count ?? cData.results?.length ?? 0)
      )
      setAttachmentCount(
        Array.isArray(aData) ? aData.length : (aData.count ?? aData.results?.length ?? 0)
      )
    } catch {
      // Scoping or initial loading error handled gracefully
    }
  }, [id])

  useEffect(() => {
    load()
    loadCounts()
    loadTransitions()
  }, [load, loadCounts, loadTransitions])

  const isAdminOrPM = user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER'
  // A TESTER may only edit issues they created (prd.md section 5).
  const canEdit = isAdminOrPM || (user.role === 'TESTER' && issue?.created_by === user.user_id)

  // Only the next statuses THIS user may pick; the control hides when empty.
  // A DEVELOPER only gets options on issues assigned to them (assignedToMe).

  async function handleStatusSubmit(e) {
    e.preventDefault()
    if (!nextStatus) return
    setStatusBusy(true)
    setStatusError('')
    try {
      const res = await api.post(`/issues/${id}/status/`, { status: nextStatus })
      setIssue(res.data)
      await loadTransitions()
      setNextStatus('')
    } catch (err) {
      setStatusError(apiErrorMessage(err, 'Could not update the status.'))
    } finally {
      setStatusBusy(false)
    }
  }

  // Load developer list when opening assign modal
  async function openAssign() {
    setAssignError('')
    setAssignTo(issue.assigned_to || '')
    setShowAssign(true)
    if (developers.length === 0) {
      try {
        const res = await api.get('/users/', { params: { role: 'DEVELOPER' } })
        setDevelopers(res.data.results || res.data || [])
      } catch (err) {
        setAssignError(apiErrorMessage(err, 'Could not load the developer list.'))
      }
    }
  }

  async function handleAssignSubmit(e) {
    e.preventDefault()
    setAssignBusy(true)
    setAssignError('')
    try {
      // Empty string = unassign (the API accepts assigned_to: null)
      const res = await api.post(`/issues/${id}/assign/`, { assigned_to: assignTo || null })
      setIssue(res.data)
      setShowAssign(false)
    } catch (err) {
      setAssignError(apiErrorMessage(err, 'Could not assign the issue.'))
    } finally {
      setAssignBusy(false)
    }
  }

  async function handleDelete() {
    setDeleteBusy(true)
    setDeleteError('')
    try {
      await api.delete(`/issues/${id}/`)
      navigate('/issues')
    } catch (err) {
      setDeleteError(apiErrorMessage(err, 'Could not delete the issue.'))
    } finally {
      setDeleteBusy(false)
    }
  }

  function tabLabel(t) {
    if (t === 'Comments') return `Comments (${commentCount})`
    if (t === 'Attachments') return `Attachments (${attachmentCount})`
    return t
  }

  if (loading) return <div className="center-note">Loading…</div>

  if (error) {
    return (
      <div className="page">
        <div className="alert alert-error">{error}</div>
        <Link className="btn btn-secondary btn-auto" to="/issues">
          Back to issues
        </Link>
      </div>
    )
  }

  if (!issue) return null

  return (
    <div className="page">
      <div className="page-head detail-head">
        <div>
          <div className="detail-id-row">
            <h1>{issue.issue_id}</h1>
            <PriorityBadge code={issue.priority} />
            <span className="muted">
              {issue.priority} - {priorityMeaning(issue.priority)} ({issue.priority_label})
            </span>
            <StatusBadge status={issue.status} />
          </div>
          <p className="detail-title">{issue.title}</p>
        </div>
        <div className="btn-group">
          {canEdit && (
            <Link className="btn btn-secondary btn-auto" to={`/issues/${issue.issue_id}/edit`}>
              Edit
            </Link>
          )}
          {isAdminOrPM && issue.status !== 'Closed' && (
            <button type="button" className="btn btn-secondary btn-auto" onClick={openAssign}>
              Assign
            </button>
          )}
          {isAdminOrPM && (
            <button
              type="button"
              className="btn btn-danger btn-auto"
              onClick={() => {
                setDeleteError('')
                setShowDelete(true)
              }}
            >
              Delete
            </button>
          )}
        </div>
      </div>

      {statusError && <div className="alert alert-error">{statusError}</div>}

      {nextOptions.length > 0 && (
        <div className="card status-card">
          <form className="status-form" onSubmit={handleStatusSubmit}>
            <label htmlFor="status-select">Change Status</label>
            <select
              id="status-select"
              value={nextStatus}
              onChange={(e) => setNextStatus(e.target.value)}
            >
              <option value="">-- Next status --</option>
              {nextOptions.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <button
              type="submit"
              className="btn btn-primary btn-auto"
              disabled={!nextStatus || statusBusy}
            >
              {statusBusy ? 'Updating…' : 'Update Status'}
            </button>
          </form>
        </div>
      )}

      <div className="card meta-grid">
        <div className="meta-item">
          <span className="meta-label">Project</span>
          {issue.project_name}
        </div>
        <div className="meta-item">
          <span className="meta-label">Type</span>
          {issue.issue_type}
        </div>
        <div className="meta-item">
          <span className="meta-label">Severity</span>
          {issue.severity}
        </div>
        <div className="meta-item">
          <span className="meta-label">Module</span>
          {issue.module || issue.component || '—'}
        </div>
        <div className="meta-item">
          <span className="meta-label">Environment</span>
          {issue.environment || '—'}
        </div>
        <div className="meta-item">
          <span className="meta-label">Business Impact</span>
          {issue.business_impact || '—'}
        </div>
        <div className="meta-item">
          <span className="meta-label">Steps to Reproduce</span>
          {issue.steps_to_reproduce || '—'}
        </div>
        <div className="meta-item">
          <span className="meta-label">Assigned To</span>
          {issue.assigned_to_name || 'Unassigned'}
        </div>
        <div className="meta-item">
          <span className="meta-label">Created</span>
          {issue.created_date}
        </div>
        <div className="meta-item">
          <span className="meta-label">Updated</span>
          {issue.updated_date}
        </div>
        <div className="meta-item">
          <span className="meta-label">Resolved</span>
          {issue.resolved_date || '—'}
        </div>
        <div className="meta-item">
          <span className="meta-label">Reported By</span>
          {issue.created_by_name}
        </div>
      </div>

      <div className="tabs" role="tablist">
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            role="tab"
            aria-selected={tab === t}
            className={`tab ${tab === t ? 'active' : ''}`}
            onClick={() => setTab(t)}
          >
            {tabLabel(t)}
          </button>
        ))}
      </div>

      <div className="card tab-panel">
        {tab === 'Details' && (
          <div className="tab-details">
            <h3 className="section-title">Description</h3>
            <p className="desc-text">{issue.description || '—'}</p>
          </div>
        )}
        {tab === 'Comments' && (
          <CommentsTab
            issueId={id}
            user={user}
            onCountChange={(count) => setCommentCount(count)}
          />
        )}
        {tab === 'Attachments' && (
          <AttachmentsTab
            issueId={id}
            user={user}
            onCountChange={(count) => setAttachmentCount(count)}
          />
        )}
        {tab === 'Activity History' && <ActivityTimeline issueId={id} />}
      </div>

      {/* Assign modal (ADMIN, PM): Issue ID read-only + Assign To = developers */}
      {showAssign && (
        <Modal
          title="Assign Issue"
          onClose={() => {
            setShowAssign(false)
            setAssignError('')
          }}
        >
          <form className="modal-body" onSubmit={handleAssignSubmit}>
            <div className="form-row">
              <label>Issue ID</label>
              <input type="text" value={issue.issue_id} readOnly disabled />
            </div>
            <div className="form-row">
              <label>Assign To</label>
              <select value={assignTo} onChange={(e) => setAssignTo(e.target.value)}>
                <option value="">Unassigned</option>
                {developers.map((d) => (
                  <option key={d.user_id} value={d.user_id}>
                    {d.display_name} ({d.email})
                  </option>
                ))}
              </select>
            </div>
            {assignError && <div className="alert alert-error">{assignError}</div>}
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-secondary btn-auto"
                onClick={() => setShowAssign(false)}
              >
                Cancel
              </button>
              <button type="submit" className="btn btn-primary btn-auto" disabled={assignBusy}>
                {assignBusy ? 'Saving…' : 'Save'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* Delete confirmation (ADMIN, PM): shows ID and title */}
      {showDelete && (
        <Modal
          title="Delete Issue"
          onClose={() => {
            setShowDelete(false)
            setDeleteError('')
          }}
        >
          <div className="modal-body">
            <p>Are you sure you want to delete this issue?</p>
            <p className="delete-summary">
              <strong>{issue.issue_id}</strong> — {issue.title}
            </p>
            {deleteError && <div className="alert alert-error">{deleteError}</div>}
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-secondary btn-auto"
                onClick={() => setShowDelete(false)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-danger btn-auto"
                onClick={handleDelete}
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
