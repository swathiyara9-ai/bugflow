/*
 * Sprints (/sprints).
 *
 * Lists all sprints with optional project / status filters.
 * ADMIN and PROJECT_MANAGER can create sprints via the "+ Create Sprint" modal.
 * DEVELOPER and TESTER see the list read-only.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from '../components/Badges'
import Modal from '../components/Modal'

export default function Sprints() {
  const { user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [projects, setProjects] = useState([])
  const [projectLoading, setProjectLoading] = useState(false)

  // Create sprint modal state
  const [showCreate, setShowCreate] = useState(false)
  const [createProject, setCreateProject] = useState('')
  const [createName, setCreateName] = useState('')
  const [createGoal, setCreateGoal] = useState('')
  const [createStart, setCreateStart] = useState('')
  const [createEnd, setCreateEnd] = useState('')
  const [createBusy, setCreateBusy] = useState(false)
  const [createError, setCreateError] = useState('')

  const requestSeq = useRef(0)

  const isManage = user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER'
  const canManageProject = (pid) =>
    user.role === 'ADMIN' || pid === user.user_id

  const loadSprints = useCallback(async () => {
    const seq = ++requestSeq.current
    setLoading(true)
    setError('')
    try {
      const params = new URLSearchParams(searchParams)
      const project = params.get('project') || ''
      const status = params.get('status') || ''
      if (project) params.set('project', project)
      else params.delete('project')
      if (status) params.set('status', status)
      else params.delete('status')

      const res = await api.get(`/sprints/?${params.toString()}`)
      if (seq !== requestSeq.current) return
      const payload = res.data
      const results = Array.isArray(payload) ? payload : payload.results ?? payload
      setData(results)
    } catch (err) {
      if (seq !== requestSeq.current) return
      setError(apiErrorMessage(err, 'Could not load sprints.'))
    } finally {
      if (seq === requestSeq.current) setLoading(false)
    }
  }, [searchParams])

  const loadProjects = useCallback(async () => {
    setProjectLoading(true)
    try {
      const res = await api.get('/projects/')
      const list = Array.isArray(res.data) ? res.data : res.data.results ?? []
      setProjects(list)
    } catch (err) {
      console.error('Could not load projects', err)
    } finally {
      setProjectLoading(false)
    }
  }, [])

  useEffect(() => {
    loadSprints()
  }, [loadSprints])

  useEffect(() => {
    loadProjects()
  }, [loadProjects])

  const handleCreateSubmit = async (e) => {
    e.preventDefault()
    setCreateError('')
    if (!createProject || !createName || !createStart || !createEnd) {
      setCreateError('Please fill in all required fields.')
      return
    }
    setCreateBusy(true)
    try {
      await api.post('/sprints/', {
        project: createProject,
        sprint_name: createName,
        goal: createGoal,
        start_date: createStart,
        end_date: createEnd,
      })
      setShowCreate(false)
      setCreateProject('')
      setCreateName('')
      setCreateGoal('')
      setCreateStart('')
      setCreateEnd('')
      loadSprints()
    } catch (err) {
      setCreateError(apiErrorMessage(err, 'Could not create sprint.'))
    } finally {
      setCreateBusy(false)
    }
  }

  if (loading && data === null) {
    return <div className="page center-screen">Loading sprints…</div>
  }

  if (error) {
    return (
      <div className="page center-screen">
        <div className="alert alert-error">{error}</div>
        <button
          className="btn btn-secondary btn-auto"
          onClick={() => {
            setError('')
            loadSprints()
          }}
        >
          Retry
        </button>
      </div>
    )
  }

  const sprints = data || []
  const empty = sprints.length === 0
  const managed = projects.filter(
    (p) => (p.project_manager_id ?? p.project_manager) === user.user_id,
  )
  const createProjects =
    user.role === 'PROJECT_MANAGER' && managed.length > 0 ? managed : projects

  return (
    <div className="page">
      <div className="page-head">
        <h1>Sprints</h1>
        {isManage && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              setCreateError('')
              setShowCreate(true)
            }}
          >
            + Create Sprint
          </button>
        )}
      </div>

      {/* Filter bar */}
      <div className="card filter-bar">
        <form onSubmit={(e) => e.preventDefault()}>
          <label style={{ marginRight: '12px' }}>Project</label>
          <select
            value={searchParams.get('project') || ''}
            onChange={(e) => {
              const p = new URLSearchParams(searchParams)
              if (e.target.value) p.set('project', e.target.value)
              else p.delete('project')
              p.delete('page')
              setSearchParams(p)
            }}
          >
            <option value="">All projects</option>
            {projects.map((p) => (
              <option key={p.project_id} value={p.project_id}>
                {p.project_name}
              </option>
            ))}
          </select>
          <label style={{ marginLeft: '16px', marginRight: '12px' }}>Status</label>
          <select
            value={searchParams.get('status') || ''}
            onChange={(e) => {
              const p = new URLSearchParams(searchParams)
              if (e.target.value) p.set('status', e.target.value)
              else p.delete('status')
              p.delete('page')
              setSearchParams(p)
            }}
          >
            <option value="">All statuses</option>
            <option value="PLANNED">Planned</option>
            <option value="ACTIVE">Active</option>
            <option value="COMPLETED">Completed</option>
          </select>
        </form>
      </div>

      {empty && (
        <div className="card empty">
          <p>No sprints found.</p>
          {isManage && (
            <button
              type="button"
              className="btn btn-primary btn-auto"
              onClick={() => {
                setCreateError('')
                setShowCreate(true)
              }}
            >
              + Create Sprint
            </button>
          )}
        </div>
      )}

      {!empty && (
        <div className="card">
          <table>
            <thead>
              <tr>
                <th>Sprint</th>
                <th>Project</th>
                <th>Dates</th>
                <th>Status</th>
                <th>Issues</th>
              </tr>
            </thead>
            <tbody>
              {sprints.map((s) => (
                <tr key={s.sprint_id}>
                  <td>
                    <Link to={`/sprints/${s.sprint_id}`}>{s.sprint_name}</Link>
                    <div className="muted">{s.sprint_id}</div>
                  </td>
                  <td>{s.project_name}</td>
                  <td>
                    {s.start_date} – {s.end_date}
                  </td>
                  <td>
                    <StatusBadge status={s.status} />
                  </td>
                  <td>—</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Create sprint modal */}
      {showCreate && (
        <Modal
          title="Create Sprint"
          onClose={() => {
            setShowCreate(false)
            setCreateError('')
          }}
        >
          <form className="modal-body" onSubmit={handleCreateSubmit}>
            <div className="form-row">
              <label>Project</label>
              <select
                value={createProject}
                onChange={(e) => setCreateProject(e.target.value)}
                disabled={!isManage}
              >
                <option value="">Select a project</option>
                {createProjects.map((p) => (
                  <option key={p.project_id} value={p.project_id}>
                    {p.project_name}
                  </option>
                ))}
              </select>
              {!isManage && (
                <span className="muted" style={{ marginLeft: '8px', fontSize: '12px' }}>
                  (PM: only projects you manage)
                </span>
              )}
            </div>
            <div className="form-row">
              <label>Sprint name</label>
              <input
                type="text"
                value={createName}
                onChange={(e) => setCreateName(e.target.value)}
                placeholder="e.g. Sprint 7"
              />
            </div>
            <div className="form-row">
              <label>Goal</label>
              <textarea
                value={createGoal}
                onChange={(e) => setCreateGoal(e.target.value)}
                rows={3}
                placeholder="What is this sprint for?"
              />
            </div>
            <div className="form-row two-up">
              <div>
                <label>Start date</label>
                <input
                  type="date"
                  value={createStart}
                  onChange={(e) => setCreateStart(e.target.value)}
                />
              </div>
              <div>
                <label>End date</label>
                <input
                  type="date"
                  value={createEnd}
                  onChange={(e) => setCreateEnd(e.target.value)}
                />
              </div>
            </div>
            {createError && <div className="alert alert-error">{createError}</div>}
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-secondary btn-auto"
                onClick={() => {
                  setShowCreate(false)
                  setCreateError('')
                }}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="btn btn-primary btn-auto"
                disabled={createBusy}
              >
                {createBusy ? 'Creating…' : 'Create Sprint'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}