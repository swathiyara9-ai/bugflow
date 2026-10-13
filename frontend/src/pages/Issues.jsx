/*
 * Issues list (/issues).
 * Table: ID, Title, Project, Type, Priority, Severity, Status, Assigned To, Actions.
 * Server-side pagination (20/page) with Previous/Next and "Showing x-y of N".
 * Search and filters arrive in Phase 4.3, so they are not built here.
 * Loading, error and empty ("No issues found") states are handled.
 */

import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { PriorityBadge, StatusBadge } from '../components/Badges'
import Modal from '../components/Modal'
import { useAuth } from '../auth/AuthContext'

export default function Issues() {
  const { user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const page = parseInt(searchParams.get('page') || '1', 10)

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Delete confirmation modal (ADMIN, PM)
  const [deleteTarget, setDeleteTarget] = useState(null) // the issue to delete
  const [deleteBusy, setDeleteBusy] = useState(false)
  const [deleteError, setDeleteError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.get('/issues/', { params: { page } })
      setData(res.data)
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not load issues.'))
    } finally {
      setLoading(false)
    }
  }, [page])

  useEffect(() => {
    load()
  }, [load])

  function goToPage(next) {
    const params = new URLSearchParams(searchParams)
    params.set('page', String(next))
    setSearchParams(params)
  }

  const results = data ? data.results : []
  const count = data ? data.count : 0
  const from = count === 0 ? 0 : (page - 1) * 20 + 1
  const to = count === 0 ? 0 : Math.min(page * 20, count)

  // Who may edit / delete (mirrors prd.md section 5). API still enforces it.
  const isAdminOrPM = user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER'

  // A TESTER may only edit issues they created; DEVELOPER never edits.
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
      // If that was the last row on this page, step back one page.
      if (page > 1 && count === (page - 1) * 20 + 1) {
        goToPage(page - 1) // triggers a reload through the effect
      } else {
        load()
      }
    } catch (err) {
      setDeleteError(apiErrorMessage(err, 'Could not delete this issue.'))
    } finally {
      setDeleteBusy(false)
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <h1>Issues</h1>
        {user.role !== 'DEVELOPER' && (
          <Link className="btn btn-primary btn-auto" to="/issues/new">
            New Issue
          </Link>
        )}
      </div>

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
                  <th>ID</th>
                  <th>Title</th>
                  <th>Project</th>
                  <th>Type</th>
                  <th>Priority</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Assigned To</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {results.map((issue) => (
                  <tr key={issue.issue_id}>
                    <td>
                      <Link to={`/issues/${issue.issue_id}`}>{issue.issue_id}</Link>
                    </td>
                    <td>{issue.title}</td>
                    <td>{issue.project_name}</td>
                    <td>{issue.issue_type}</td>
                    <td>
                      <PriorityBadge code={issue.priority} />
                    </td>
                    <td>{issue.severity}</td>
                    <td>
                      <StatusBadge status={issue.status} />
                    </td>
                    <td>{issue.assigned_to_name || '—'}</td>
                    <td className="actions">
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
                onClick={() => goToPage(page - 1)}
              >
                Previous
              </button>
              <button
                className="btn btn-sm"
                disabled={!data.next}
                onClick={() => goToPage(page + 1)}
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
