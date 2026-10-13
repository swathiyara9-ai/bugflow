/*
 * Projects (/projects, all roles) — read-only list (Phase 4.2).
 * GET /api/projects/ (paginated, 20/page). No create/edit screens in M1
 * through this page (Phase 5 scope rules: project management screens are
 * not part of Day 4).
 */

import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'

export default function Projects() {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = parseInt(searchParams.get('page') || '1', 10)

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    setLoading(true)
    setError('')
    api
      .get('/projects/', { params: { page } })
      .then((res) => {
        if (alive) setData(res.data)
      })
      .catch((err) => {
        if (alive) setError(apiErrorMessage(err, 'Could not load projects.'))
      })
      .finally(() => {
        if (alive) setLoading(false)
      })
    return () => {
      alive = false
    }
  }, [page])

  function goToPage(next) {
    const params = new URLSearchParams(searchParams)
    params.set('page', String(next))
    setSearchParams(params)
  }

  const results = data ? data.results : []
  const count = data ? data.count : 0
  const from = count === 0 ? 0 : (page - 1) * 20 + 1
  const to = count === 0 ? 0 : Math.min(page * 20, count)

  return (
    <div className="page">
      <h1>Projects</h1>

      {loading && <div className="center-note">Loading…</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {!loading && !error && results.length === 0 && (
        <div className="empty-state">No projects found</div>
      )}

      {!loading && !error && results.length > 0 && (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Description</th>
                  <th>Project Manager</th>
                  <th>Created</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {results.map((project) => (
                  <tr key={project.project_id}>
                    <td>{project.project_id}</td>
                    <td>{project.project_name}</td>
                    <td className="title-cell">{project.description || '—'}</td>
                    <td>{project.project_manager_name || '—'}</td>
                    <td>{project.created_date}</td>
                    <td>{project.lifecycle_status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pager">
            <span>
              Showing {from}–{to} of {count} projects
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
    </div>
  )
}
