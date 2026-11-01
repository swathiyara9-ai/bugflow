/*
 * AttachmentsTab component for the Issue Details page.
 *
 * Displays attachments with an icon by type, file name, size (KB/MB),
 * uploader, date, and description.
 * Allows downloading via API client as a blob, uploading with client-side checks
 * (png/jpg/jpeg/pdf/txt/log, max 5 MB, max 10 files) and server error handling,
 * and deletion with confirmation for uploader, ADMIN, and PM.
 */

import { useCallback, useEffect, useState } from 'react'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'

const ALLOWED_EXTENSIONS = ['png', 'jpg', 'jpeg', 'pdf', 'txt', 'log']
const MAX_FILE_SIZE = 5 * 1024 * 1024 // 5 MB
const MAX_ATTACHMENTS = 10

function formatSize(bytes) {
  if (bytes == null || isNaN(bytes)) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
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

function iconForContentType(ct, filename = '') {
  const ext = (filename.split('.').pop() || '').toLowerCase()
  if (ct === 'image/png' || ct === 'image/jpeg' || ['png', 'jpg', 'jpeg'].includes(ext)) {
    return '🖼️'
  }
  if (ct === 'application/pdf' || ext === 'pdf') {
    return '📕'
  }
  if (ct === 'text/plain' || ['txt', 'log'].includes(ext)) {
    return '📝'
  }
  return '📄'
}

export default function AttachmentsTab({ issueId, user, onCountChange }) {
  const { user: authUser } = useAuth()
  const me = user || authUser

  const [attachments, setAttachments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Upload state
  const [file, setFile] = useState(null)
  const [description, setDescription] = useState('')
  const [uploading, setUploading] = useState(false)
  const [clientError, setClientError] = useState('')
  const [uploadError, setUploadError] = useState('')
  const [actionError, setActionError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.get(`/issues/${issueId}/attachments/`)
      const data = res.data
      const list = Array.isArray(data) ? data : (data.results || [])
      setAttachments(list)
      const count = Array.isArray(data) ? list.length : (data.count ?? list.length)
      if (onCountChange) onCountChange(count)
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not load attachments.'))
    } finally {
      setLoading(false)
    }
  }, [issueId, onCountChange])

  useEffect(() => {
    load()
  }, [load])

  function handleFileChange(e) {
    setClientError('')
    setUploadError('')
    const selected = e.target.files && e.target.files[0]
    if (!selected) {
      setFile(null)
      return
    }

    const parts = selected.name.split('.')
    const ext = parts.length > 1 ? parts.pop().toLowerCase() : ''
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      setClientError(
        `File type .${ext || 'unknown'} is not allowed. Allowed types: png, jpg, jpeg, pdf, txt, log.`
      )
      setFile(null)
      e.target.value = ''
      return
    }

    if (selected.size > MAX_FILE_SIZE) {
      setClientError('File is too large (max 5 MB).')
      setFile(null)
      e.target.value = ''
      return
    }

    if (attachments.length >= MAX_ATTACHMENTS) {
      setClientError('Maximum of 10 attachments per issue reached.')
      setFile(null)
      e.target.value = ''
      return
    }

    setFile(selected)
  }

  async function handleUpload(e) {
    e.preventDefault()
    setClientError('')
    setUploadError('')
    setActionError('')

    if (!file) {
      setClientError('Please select a file to upload.')
      return
    }

    if (attachments.length >= MAX_ATTACHMENTS) {
      setClientError('Maximum of 10 attachments per issue reached.')
      return
    }

    setUploading(true)
    try {
      const formData = new FormData()
      formData.append('file', file)
      if (description.trim()) {
        formData.append('description', description.trim())
      }

      await api.post(`/issues/${issueId}/attachments/`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })

      // Reset form on success
      setFile(null)
      setDescription('')
      const fileInput = document.getElementById('attach-file-input')
      if (fileInput) fileInput.value = ''

      await load()
    } catch (err) {
      setUploadError(apiErrorMessage(err, 'Could not upload the file.'))
    } finally {
      setUploading(false)
    }
  }

  async function handleDownload(att) {
    setActionError('')
    try {
      const res = await api.get(`/issues/${issueId}/attachments/${att.id}/download/`, {
        responseType: 'blob',
      })
      const blob = new Blob([res.data], { type: att.content_type || 'application/octet-stream' })
      const downloadUrl = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = downloadUrl
      link.setAttribute('download', att.original_name)
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(downloadUrl)
    } catch (err) {
      setActionError(apiErrorMessage(err, 'Could not download the file.'))
    }
  }

  async function handleDelete(att) {
    setActionError('')
    if (!window.confirm(`Are you sure you want to delete "${att.original_name}"?`)) return
    try {
      await api.delete(`/issues/${issueId}/attachments/${att.id}/`)
      await load()
    } catch (err) {
      setActionError(apiErrorMessage(err, 'Could not delete the attachment.'))
    }
  }

  const isAdminOrPM = me?.role === 'ADMIN' || me?.role === 'PROJECT_MANAGER'

  if (loading) return <div className="center-note">Loading attachments…</div>
  if (error) return <div className="alert alert-error">{error}</div>

  return (
    <div className="attachments-tab">
      {actionError && <div className="alert alert-error">{actionError}</div>}

      {attachments.length === 0 ? (
        <p className="muted empty-note">No attachments yet.</p>
      ) : (
        <div className="attachments-list">
          {attachments.map((a) => {
            const isUploader = me && a.uploaded_by === me.user_id
            const canDelete = isUploader || isAdminOrPM
            const timeInfo = formatTime(a.created_at)

            return (
              <div key={a.id} className="attachment-row">
                <div
                  className="attachment-icon"
                  aria-hidden="true"
                  title={a.content_type || 'File'}
                >
                  {iconForContentType(a.content_type, a.original_name)}
                </div>

                <div className="attachment-info">
                  <div className="attachment-name" title={a.original_name}>
                    {a.original_name}
                  </div>
                  <div className="attachment-meta">
                    <span className="attachment-size">{formatSize(a.size_bytes)}</span>
                    <span className="meta-sep">·</span>
                    <span className="attachment-uploader">
                      {a.uploaded_by_name || 'Unknown user'}
                    </span>
                    <span className="meta-sep">·</span>
                    <span className="attachment-date" title={timeInfo.full}>
                      {timeInfo.display}
                    </span>
                  </div>
                  {a.description && <div className="attachment-desc">{a.description}</div>}
                </div>

                <div className="attachment-actions">
                  <button
                    type="button"
                    className="btn btn-secondary btn-auto"
                    onClick={() => handleDownload(a)}
                  >
                    Download
                  </button>
                  {canDelete && (
                    <button
                      type="button"
                      className="btn btn-danger btn-auto"
                      onClick={() => handleDelete(a)}
                    >
                      Delete
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      <form className="upload-form" onSubmit={handleUpload}>
        <h3 className="upload-form-title">Upload Attachment</h3>
        <div className="form-row">
          <label htmlFor="attach-file-input">Select File (max 5 MB)</label>
          <input
            id="attach-file-input"
            type="file"
            accept=".png,.jpg,.jpeg,.pdf,.txt,.log"
            onChange={handleFileChange}
            disabled={uploading || attachments.length >= MAX_ATTACHMENTS}
          />
          <span className="form-hint">
            Allowed formats: PNG, JPG, JPEG, PDF, TXT, LOG (up to 10 files per issue)
          </span>
        </div>

        <div className="form-row">
          <label htmlFor="attach-desc-input">Description (optional)</label>
          <input
            id="attach-desc-input"
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            maxLength={200}
            placeholder="Brief description of this attachment..."
            disabled={uploading}
          />
        </div>

        {clientError && <div className="alert alert-error">{clientError}</div>}
        {uploadError && <div className="alert alert-error">{uploadError}</div>}

        <div className="upload-form-actions">
          <button
            type="submit"
            className="btn btn-primary btn-auto"
            disabled={!file || uploading || attachments.length >= MAX_ATTACHMENTS}
          >
            {uploading ? 'Uploading…' : 'Upload File'}
          </button>
        </div>
      </form>
    </div>
  )
}
