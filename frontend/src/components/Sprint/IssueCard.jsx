/* IssueCard.jsx (sprint board)
 * Uses GET /issues/{id}/transitions/ for status control
 * Only shows allowed next statuses from the transitions endpoint
 */

import React, { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, apiErrorMessage } from '@/api'

const IssueCard = () => {
  const { issueId } = useParams()
  const [status, setStatus] = useState('')
  const [transitions, setTransitions] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Fetch transitions from backend
    try {
      const response = await api.get(`/issues/${issueId}/transitions/`)
      const data = response.data
      if (response.status === 200) {
        setStatus(data.current)
        setTransitions(data.allowed)
      } else {
        setMessage(apiErrorMessage(response) || 'Failed to load transitions')
      }
    } catch (err) {
      setMessage(apiErrorMessage(err) || 'Failed to load transitions')
    }
    setLoading(false)
  }, [issueId])

  if (loading) return <div>Loading issue...</div>

  const handleStatusChange = newStatus => {
    try {
      const response = await api.post(`/issues/${issueId}/status/`, { status: newStatus })
      if (response.status === 200) {
        window.location.reload()
      } else {
        setMessage(apiErrorMessage(response) || 'Invalid transition')
      }
    } catch (err) {
      setMessage(apiErrorMessage(err) || 'Invalid transition')
    }
  }

  if (transitions.length === 0) return <div>No transitions available</div>

  return (
    <div className="issue-card">
      <div className="issue-status">
        <span>{status || '—'}</span>
        <select onChange={(e) => handleStatusChange(e.target.value)}>
          {transitions.map(t => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>
    </div>
  )
}

export default IssueCard