/*
 * ActivityTimeline component for the Issue Details page.
 *
 * Displays issue activity timeline (dot, message, actor, timestamp) newest first
 * with pagination support ("Load more" button) and local timestamps.
 */

import { useCallback, useEffect, useState } from 'react'
import api, { apiErrorMessage } from '../api/client'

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

export default function ActivityTimeline({ issueId, onCountChange }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [nextUrl, setNextUrl] = useState(null)
  const [loadingMore, setLoadingMore] = useState(false)
  const [loadMoreError, setLoadMoreError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.get(`/issues/${issueId}/activity/`)
      const data = res.data
      const list = Array.isArray(data) ? data : (data.results || [])
      setItems(list)
      setNextUrl(Array.isArray(data) ? null : (data.next || null))
      const count = Array.isArray(data) ? list.length : (data.count ?? list.length)
      if (onCountChange) onCountChange(count)
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not load activity history.'))
    } finally {
      setLoading(false)
    }
  }, [issueId, onCountChange])

  useEffect(() => {
    load()
  }, [load])

  async function handleLoadMore() {
    if (!nextUrl) return
    setLoadingMore(true)
    setLoadMoreError('')
    try {
      let fetchUrl = nextUrl
      try {
        const parsed = new URL(nextUrl)
        if (parsed.pathname.startsWith('/api/')) {
          fetchUrl = parsed.pathname.slice(4) + parsed.search
        } else {
          fetchUrl = parsed.pathname + parsed.search
        }
      } catch {
        // nextUrl was already a relative path
      }

      const res = await api.get(fetchUrl)
      const data = res.data
      const list = Array.isArray(data) ? data : (data.results || [])
      setItems((prev) => [...prev, ...list])
      setNextUrl(Array.isArray(data) ? null : (data.next || null))
    } catch (err) {
      setLoadMoreError(apiErrorMessage(err, 'Could not load more activity.'))
    } finally {
      setLoadingMore(false)
    }
  }

  if (loading) return <div className="center-note">Loading activity history…</div>
  if (error) return <div className="alert alert-error">{error}</div>

  if (items.length === 0) {
    return <p className="muted empty-note">No activity recorded yet.</p>
  }

  return (
    <div className="activity-timeline-container">
      <div className="activity-timeline">
        {items.map((item) => {
          const timeInfo = formatTime(item.created_at)
          return (
            <div key={item.id} className="activity-item">
              <div className="activity-indicator">
                <div className="activity-dot" aria-hidden="true" />
                <div className="activity-line" aria-hidden="true" />
              </div>
              <div className="activity-content">
                <div className="activity-message">{item.message}</div>
                <div className="activity-meta">
                  <span className="activity-actor">
                    {item.actor_name || (item.actor ? 'User' : 'System')}
                  </span>
                  {item.actor_role && (
                    <>
                      <span className="meta-sep">·</span>
                      <span className="activity-role">{item.actor_role}</span>
                    </>
                  )}
                  <span className="meta-sep">·</span>
                  <span className="activity-time" title={timeInfo.full}>
                    {timeInfo.display}
                  </span>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {loadMoreError && <div className="alert alert-error">{loadMoreError}</div>}

      {nextUrl && (
        <div className="activity-load-more">
          <button
            type="button"
            className="btn btn-secondary btn-auto"
            onClick={handleLoadMore}
            disabled={loadingMore}
          >
            {loadingMore ? 'Loading…' : 'Load more'}
          </button>
        </div>
      )}
    </div>
  )
}
