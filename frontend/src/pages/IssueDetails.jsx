/*
 * Issue Details (/issues/:id).
 *
 * Displays the full issue (ID, priority, title, status, project, type, severity,
 * module, environment, business impact, steps to reproduce, assignee, dates),
 * forward-only status updates, assign and delete modals for ADMIN and PM,
 * tabbed navigation (Details, Comments, Attachments, Activity History),
 * and a dedicated GitHub section showing linked commits with a Link Commit modal.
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

  // GitHub references state
  const [githubRefs, setGithubRefs] = useState([])
  const [ghLoading, setGhLoading] = useState(true)
  const [ghError, setGhError] = useState('')
  const [deletingLinkId, setDeletingLinkId] = useState(null)

  // Link Commit modal state
  const [showLinkModal, setShowLinkModal] = useState(false)
  const [repos, setRepos] = useState([])
  const [linkRepo, setLinkRepo] = useState('')
  const [linkSha, setLinkSha] = useState('')
  const [linkMessage, setLinkMessage] = useState('')
  const [linkBusy, setLinkBusy] = useState(false)
  const [linkError, setLinkError] = useState('')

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

  const loadGitHubRefs = useCallback(async () => {
    setGhLoading(true)
    setGhError('')
    try {
      const res = await api.get(`/issues/${id}/github/`)
      setGithubRefs(Array.isArray(res.data) ? res.data : [])
    } catch (err) {
      setGhError(apiErrorMessage(err, 'Could not load GitHub references.'))
    } finally {
      setGhLoading(false)
    }
  }, [id])

  async function loadRepos() {
    try {
      const res = await api.get('/github/repos/')
      const list = Array.isArray(res.data) ? res.data : []
      setRepos(list)
      if (list.length > 0 && !linkRepo) {
        const first = list[0]
        setLinkRepo(typeof first === 'string' ? first : first.repo)
      }
    } catch (err) {
      setLinkError(apiErrorMessage(err, 'Could not load connected repositories.'))
    }
  }

  useEffect(() => {
    load()
    loadCounts()
    loadTransitions()
    loadGitHubRefs()
  }, [load, loadCounts, loadTransitions, loadGitHubRefs])

  const isAdminOrPM = user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER'
  // A TESTER may only edit issues they created (prd.md section 5).
  const canEdit = isAdminOrPM || (user.role === 'TESTER' && issue?.created_by === user.user_id)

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

  async function handleLinkCommit(e) {
    e.preventDefault()
    if (!linkRepo || !linkSha || !linkMessage) return
    setLinkBusy(true)
    setLinkError('')
    try {
      await api.post('/github/link/', {
        issue_id: id,
        repo: linkRepo,
        commit_sha: linkSha.trim(),
        commit_message: linkMessage.trim(),
      })
      await loadGitHubRefs()
      setShowLinkModal(false)
      setLinkSha('')
      setLinkMessage('')
    } catch (err) {
      setLinkError(apiErrorMessage(err, 'Could not link commit to this issue.'))
    } finally {
      setLinkBusy(false)
    }
  }

  async function handleDeleteCommit(linkId) {
    if (!window.confirm('Are you sure you want to delete this linked commit?')) {
      return
    }
    setDeletingLinkId(linkId)
    setGhError('')
    try {
      await api.delete(`/github/links/${linkId}/`)
      await loadGitHubRefs()
    } catch (err) {
      setGhError(apiErrorMessage(err, 'Could not delete the linked commit.'))
    } finally {
      setDeletingLinkId(null)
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

            {/* GitHub Integration Section */}
            <div className="github-section" style={{ marginTop: '28px', borderTop: '1px solid var(--border)', paddingTop: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                <div>
                  <h3 className="section-title" style={{ margin: 0 }}>GitHub References</h3>
                  <span className="muted" style={{ fontSize: '12px' }}>Linked commits and pull request changes</span>
                </div>
                {isAdminOrPM && (
                  <button
                    type="button"
                    className="btn btn-secondary btn-auto"
                    onClick={() => {
                      setLinkError('')
                      setShowLinkModal(true)
                      loadRepos()
                    }}
                  >
                    + Link Commit
                  </button>
                )}
              </div>

              {ghLoading && <p className="muted">Loading GitHub references…</p>}
              {ghError && <div className="alert alert-error">{ghError}</div>}

              {!ghLoading && !ghError && githubRefs.length === 0 && (
                <p className="muted empty-note">No GitHub references yet.</p>
              )}

              {!ghLoading && !ghError && githubRefs.length > 0 && (
                <div className="github-refs-list" style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {githubRefs.map((ref) => (
                    <div
                      key={ref.id}
                      className="card"
                      style={{
                        padding: '12px 16px',
                        backgroundColor: '#fafbfc',
                        border: '1px solid var(--border)',
                        borderRadius: '6px',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap', gap: '8px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                          <span style={{ fontWeight: 600, color: 'var(--navy)', fontSize: '13px' }}>
                            {ref.repo}
                          </span>
                          <a
                            href={ref.commit_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={{
                              fontFamily: 'monospace',
                              fontSize: '13px',
                              fontWeight: 600,
                              color: 'var(--blue)',
                              textDecoration: 'none',
                              backgroundColor: '#f1f5f9',
                              padding: '2px 6px',
                              borderRadius: '4px',
                              border: '1px solid #cbd5e1',
                            }}
                            title="Open commit on GitHub"
                          >
                            {ref.commit_sha ? ref.commit_sha.slice(0, 7) : 'commit'} ↗
                          </a>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                          <span className="muted" style={{ fontSize: '12px' }}>
                            Linked by {ref.linked_by_name || 'User'} • {new Date(ref.created_at).toLocaleDateString()}
                          </span>
                          {isAdminOrPM && (
                            <button
                              type="button"
                              className="btn btn-sm btn-auto"
                              style={{
                                padding: '2px 8px',
                                fontSize: '11px',
                                color: '#b91c1c',
                                backgroundColor: '#fef2f2',
                                border: '1px solid #fecaca',
                                borderRadius: '4px',
                                cursor: deletingLinkId === ref.id ? 'not-allowed' : 'pointer',
                              }}
                              disabled={deletingLinkId === ref.id}
                              onClick={() => handleDeleteCommit(ref.id)}
                            >
                              {deletingLinkId === ref.id ? 'Deleting…' : 'Delete'}
                            </button>
                          )}
                        </div>
                      </div>
                      <p style={{ margin: '8px 0 0', fontSize: '14px', color: '#334155', whiteSpace: 'pre-wrap' }}>
                        {ref.commit_message}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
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

      {/* Link Commit modal (ADMIN, PM) */}
      {showLinkModal && (
        <Modal
          title="Link GitHub Commit"
          onClose={() => {
            setShowLinkModal(false)
            setLinkError('')
          }}
        >
          <form className="modal-body" onSubmit={handleLinkCommit}>
            <div className="form-row">
              <label htmlFor="repo-select">Repository</label>
              <select
                id="repo-select"
                value={linkRepo}
                onChange={(e) => setLinkRepo(e.target.value)}
                required
              >
                <option value="">-- Select connected repository --</option>
                {repos.map((r) => {
                  const val = typeof r === 'string' ? r : r.repo
                  const label = typeof r === 'string' ? r : `${r.repo} (${r.project_name || r.project_id})`
                  return (
                    <option key={`${r.project_id || ''}-${val}`} value={val}>
                      {label}
                    </option>
                  )
                })}
              </select>
            </div>

            <div className="form-row">
              <label htmlFor="commit-sha">Commit SHA</label>
              <input
                id="commit-sha"
                type="text"
                value={linkSha}
                onChange={(e) => setLinkSha(e.target.value)}
                placeholder="e.g. 7a8b9c0 or full SHA"
                required
              />
            </div>

            <div className="form-row">
              <label htmlFor="commit-msg">Commit Message</label>
              <textarea
                id="commit-msg"
                rows={3}
                value={linkMessage}
                onChange={(e) => setLinkMessage(e.target.value)}
                placeholder="Commit message headline or summary..."
                required
              />
            </div>

            {linkError && <div className="alert alert-error">{linkError}</div>}

            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-secondary btn-auto"
                onClick={() => {
                  setShowLinkModal(false)
                  setLinkError('')
                }}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="btn btn-primary btn-auto"
                disabled={linkBusy || !linkRepo || !linkSha || !linkMessage}
              >
                {linkBusy ? 'Linking…' : 'Link Commit'}
              </button>
            </div>
          </form>
        </Modal>
      )}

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
