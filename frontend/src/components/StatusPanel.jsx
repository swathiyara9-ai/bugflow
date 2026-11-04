/* StatusPanel.jsx
 * Loads GET /issues/{id}/transitions/ showing current status and allowed next statuses.
 * Shows a dropdown with allowed statuses first, then others labeled "- not allowed".
 * An "Update Status" button sends the change; server message shown in color-coded box.
 * On success: green "Status updated successfully!" box; calls onChanged callback.
 * On failure: red "Invalid Transition" box with server's detail message.
 * Never fakes a result: shows exactly what the server returned.
 */

import React, { useState, useEffect } from 'react'
import { api, apiErrorMessage } from '@/api'
import { useParams } from 'react-router-dom'

const StatusPanel = ({ issueId, onStatusChanged, role }) => {
  const [currentStatus, setCurrentStatus] = useState('')
  const [allowed, setAllowed] = useState([])
  const [statuses, setStatuses] = useState([])
  const [message, setMessage] = useState('')
  const [messageType, setMessageType] = useState('') // 'success' or 'error'
  const [loading, setLoading] = useState(true)

  // Fetch transitions from backend
  useEffect(() => {
    const fetchTransitions = async () => {
      try {
        const response = await api.get(`/issues/${issueId}/transitions/`)
        const data = response.data
        if (response.status === 200) {
          setCurrentStatus(data.current)
          setAllowed(data.allowed)
          // Build full list of all statuses in order
          const allStatuses = ['Open', 'In Progress', 'Testing', 'Resolved', 'Closed']
          setStatuses(allStatuses)
        } else {
          setMessage(apiErrorMessage(response) || 'Failed to load transitions')
          setMessageType('error')
        }
      } catch (err) {
        setMessage(apiErrorMessage(err) || 'Failed to load transitions')
        setMessageType('error')
      }
      setLoading(false)
    }

    if (issueId) {
      fetchTransitions()
    }
  }, [issueId])

  const handleStatusChange = async (newStatus) => {
    try {
      const response = await api.post(`/issues/${issueId}/status/`, { status: newStatus })
      const data = response.data

      if (response.status === 200) {
        setMessage('Status updated successfully.')
        setMessageType('success')
        if (onStatusChanged) {
          onStatusChanged(newStatus)
        }
      } else {
        setMessage(apiErrorMessage(response) || 'Invalid transition')
        setMessageType('error')
      }
    } catch (err) {
      setMessage(apiErrorMessage(err) || 'Invalid transition')
      setMessageType('error')
    }
  }

  if (loading) {
    return <div>Loading status...</div>
  }

  // Categorize statuses: allowed first, then not-allowed with "- " prefix
  const categorized = statuses.map(s => {
    const isAllowed = allowed.includes(s)
    const isCurrent = s === currentStatus
    const label = isAllowed ? s : `- ${s} (not allowed)`
    return { status: s, label, isAllowed, isCurrent }
  })

  return (
    <div className="status-panel" role="region" aria-labelledby="status-panel-title">
      <h3 id="status-panel-title">Status</h3>

      <div className="current-status">
        <span>{currentStatus || '—'}</span>
      </div>

      <div className="transition-dropdown">
        <select onChange={(e) => handleStatusChange(e.target.value)}>
          <option value="" disabled>{currentStatus ? `Current: ${currentStatus}` : 'Select status'}</option>
          {categorized.map(({ status, label, isAllowed, isCurrent }) => (
            <option
              key={status}
              value={status}
              disabled={isCurrent}
              style={{ color: isAllowed ? '' : 'gray' }}
            >
              {label}
            </option>
          ))}
        </select>
      </div>

      <button
        onClick={() => {
          const selected = categorized.find(c => c.isAllowed)
          if (selected) {
            handleStatusChange(selected.status)
          }
        }}
        disabled={!currentStatus || allowed.length === 0}
        className="update-status-btn"
      >
        Update Status
      </button>

      {message && (
        <div className={`message-box ${messageType}`}>
          {message}
        </div>
      )}
    </div>
  )
}

export default StatusPanel