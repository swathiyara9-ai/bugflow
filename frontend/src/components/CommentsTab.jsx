/*
 * CommentsTab component for the Issue Details page.
 *
 * Displays issue comments oldest first with initials avatar, author name,
 * role badge, local timestamp (full timestamp on hover), and "edited" marker.
 * Author can edit/delete; ADMIN and PM can delete.
 * Renders plain text only with preserved line breaks (no dangerouslySetInnerHTML).
 */

import { useCallback, useEffect, useState } from 'react'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'

function getInitials(name) {
  if (!name) return '?'
  const parts = name.trim().split(/\s+/)
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

function formatTime(iso) {
  if (!iso) return { display: '', full: '' }
  const d = new Date(iso)
  return {
    display: d.toLocaleString(),
    full: d.toLocaleString(undefined, {
      weekday: 'short',
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      second: '2-digit',
    }),
  }
}

export default function CommentsTab({ issueId, user, onCountChange }) {
  const { user: authUser } = useAuth()
  const me = user || authUser

  const [comments, setComments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // New comment input
  const [body, setBody] = useState('')
  const [posting, setPosting] = useState(false)
  const [postError, setPostError] = useState('')

  // Inline comment editing
  const [editingId, setEditingId] = useState(null)
  const [editBody, setEditBody] = useState('')
  const [editBusy, setEditBusy] = useState(false)
  const [editError, setEditError] = useState('')

  // Action menu popover
  const [openMenuId, setOpenMenuId] = useState(null)
  const [actionError, setActionError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.get(`/issues/${issueId}/comments/`)
      const data = res.data
      const list = Array.isArray(data) ? data : (data.results || [])
      setComments(list)
      const count = Array.isArray(data) ? list.length : (data.count ?? list.length)
      if (onCountChange) onCountChange(count)
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not load comments.'))
    } finally {
      setLoading(false)
    }
  }, [issueId, onCountChange])

  useEffect(() => {
    load()
  }, [load])

  // Close open menu on outside click
  useEffect(() => {
    function handleClickOutside(e) {
      if (!e.target.closest('.comment-menu-wrapper')) {
        setOpenMenuId(null)
      }
    }
    if (openMenuId !== null) {
      document.addEventListener('click', handleClickOutside)
      return () => document.removeEventListener('click', handleClickOutside)
    }
  }, [openMenuId])

  async function handlePost(e) {
    e.preventDefault()
    const trimmed = body.trim()
    if (!trimmed) return
    setPosting(true)
    setPostError('')
    try {
      await api.post(`/issues/${issueId}/comments/`, { body: trimmed })
      setBody('')
      await load()
    } catch (err) {
      setPostError(apiErrorMessage(err, 'Could not post the comment.'))
    } finally {
      setPosting(false)
    }
  }

  function startEdit(comment) {
    setEditingId(comment.id)
    setEditBody(comment.body)
    setEditError('')
    setOpenMenuId(null)
  }

  function cancelEdit() {
    setEditingId(null)
    setEditBody('')
    setEditError('')
  }

  async function handleSaveEdit(cid) {
    const trimmed = editBody.trim()
    if (!trimmed) return
    setEditBusy(true)
    setEditError('')
    try {
      await api.patch(`/issues/${issueId}/comments/${cid}/`, { body: trimmed })
      setEditingId(null)
      setEditBody('')
      await load()
    } catch (err) {
      setEditError(apiErrorMessage(err, 'Could not update the comment.'))
    } finally {
      setEditBusy(false)
    }
  }

  async function handleDelete(cid) {
    setOpenMenuId(null)
    if (!window.confirm('Are you sure you want to delete this comment?')) return
    setActionError('')
    try {
      await api.delete(`/issues/${issueId}/comments/${cid}/`)
      await load()
    } catch (err) {
      setActionError(apiErrorMessage(err, 'Could not delete the comment.'))
    }
  }

  const isAdminOrPM = me?.role === 'ADMIN' || me?.role === 'PROJECT_MANAGER'

  if (loading) return <div className="center-note">Loading comments…</div>
  if (error) return <div className="alert alert-error">{error}</div>

  return (
    <div className="comments-tab">
      {actionError && <div className="alert alert-error">{actionError}</div>}

      {comments.length === 0 ? (
        <p className="muted empty-note">No comments yet. Be the first to comment.</p>
      ) : (
        <div className="comments-list">
          {comments.map((c) => {
            const isAuthor = me && c.author === me.user_id
            const canEdit = isAuthor
            const canDelete = isAuthor || isAdminOrPM
            const timeInfo = formatTime(c.created_at)

            return (
              <div key={c.id} className="comment">
                <div className="comment-avatar" aria-hidden="true">
                  {getInitials(c.author_name)}
                </div>
                <div className="comment-body">
                  <div className="comment-head">
                    <div className="comment-meta-left">
                      <span className="comment-author">{c.author_name || 'Anonymous'}</span>
                      {c.author_role && (
                        <span className="role-pill comment-role">{c.author_role}</span>
                      )}
                      <span className="comment-time" title={timeInfo.full}>
                        {timeInfo.display}
                      </span>
                      {c.is_edited && (
                        <span
                          className="comment-edited"
                          title={
                            c.updated_at
                              ? `Edited at ${new Date(c.updated_at).toLocaleString()}`
                              : 'Edited'
                          }
                        >
                          (edited)
                        </span>
                      )}
                    </div>

                    {(canEdit || canDelete) && (
                      <div className="comment-menu-wrapper">
                        <button
                          type="button"
                          className="menu-btn"
                          aria-label="Comment options"
                          onClick={() => setOpenMenuId(openMenuId === c.id ? null : c.id)}
                        >
                          ⋮
                        </button>
                        {openMenuId === c.id && (
                          <div className="menu-dropdown">
                            {canEdit && (
                              <button
                                type="button"
                                className="menu-item"
                                onClick={() => startEdit(c)}
                              >
                                Edit
                              </button>
                            )}
                            {canDelete && (
                              <button
                                type="button"
                                className="menu-item menu-item-danger"
                                onClick={() => handleDelete(c.id)}
                              >
                                Delete
                              </button>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {editingId === c.id ? (
                    <div className="comment-edit">
                      <textarea
                        value={editBody}
                        onChange={(e) => setEditBody(e.target.value)}
                        rows={3}
                        maxLength={2000}
                        placeholder="Edit comment..."
                      />
                      {editError && <div className="alert alert-error">{editError}</div>}
                      <div className="comment-edit-actions">
                        <button
                          type="button"
                          className="btn btn-secondary btn-auto"
                          onClick={cancelEdit}
                          disabled={editBusy}
                        >
                          Cancel
                        </button>
                        <button
                          type="button"
                          className="btn btn-primary btn-auto"
                          onClick={() => handleSaveEdit(c.id)}
                          disabled={!editBody.trim() || editBusy}
                        >
                          {editBusy ? 'Saving…' : 'Save'}
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="comment-text">{c.body}</div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      <form className="comment-form" onSubmit={handlePost}>
        <label htmlFor="new-comment-body" className="form-label">
          Write a comment...
        </label>
        <textarea
          id="new-comment-body"
          placeholder="Write a comment..."
          value={body}
          onChange={(e) => setBody(e.target.value)}
          rows={3}
          maxLength={2000}
        />
        {postError && <div className="alert alert-error">{postError}</div>}
        <div className="comment-form-actions">
          <button
            type="submit"
            className="btn btn-primary btn-auto"
            disabled={!body.trim() || posting}
          >
            {posting ? 'Posting…' : 'Post Comment'}
          </button>
        </div>
      </form>
    </div>
  )
}
