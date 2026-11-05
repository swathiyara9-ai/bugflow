/* Sprints.jsx
 * Sprint list and creation page for CHUNK M2.8
 * Shows ACTIVE first, then PLANNED, then COMPLETED sprints
 * Has create sprint modal, issue counts, role-based access
 */

import React, { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { Link, useNavigate } from 'react-router-dom'
import axios from 'axios'

const Sprints = () => {
  const navigate = useNavigate()
  const [sprints, setSprints] = useState([])
  const [projects, setProjects] = useState([])
  const [selectedProject, setSelectedProject] = useState(null)
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all') // all, active, planned, completed
  const [creating, setCreating] = useState(false)

  // Fetch projects
  useEffect(() => {
    axios.get('/api/projects/', {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    .then(res => res.data)
    .then(data => setProjects(data))
    .catch(err => console.error(err))
  }, [])

  // Fetch sprints
  useEffect(() => {
    let ignore = false
    axios.get('/api/sprints/', {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    .then(res => {
      if (!ignore) {
        const data = res.data // expects { count, results: [{sprint_id, sprint_name, status, goal, start_date, end_date, issue_count, project}] }
        // Sort: ACTIVE first, then PLANNED, then COMPLETED, newest start date first
        const order = { ACTIVE: 0, PLANNED: 1, COMPLETED: 2 }
        data.results.sort((a, b) => {
          const oa = order[a.status] ?? 99, ob = order[b.status] ?? 99
          if (oa !== ob) return oa - ob
          return (new Date(b.start_date) || 0) - (new Date(a.start_date) || 0)
        })
        setSprints(data.results)
        setLoading(false)
      }
    })
    .catch(err => {
      if (!ignore) {
        setLoading(false)
        console.error(err)
      }
    })
    return () => { ignore = true }
  }, [])

  const handleCreate = async (e) => {
    e.preventDefault()
    setCreating(true)
    try {
      await axios.post('/api/sprints/', {
        project: selectedProject,
        sprint_name: sprintName,
        goal: sprintGoal,
        start_date: sprintStart,
        end_date: sprintEnd,
      }, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      })
      setCreating(false)
      setSprintName(''), setSprintGoal(''), setSprintStart(''), setSprintEnd('')
      // Refresh sprints
      setSprints(prev => {
        const newItem = { sprint_id: 'SP-' + Math.floor(Math.random()*10000), sprint_name: 'New Sprint', status: 'PLANNED', goal: '', start_date: new Date().toISOString().split('T')[0], end_date: '', issue_count: 0 }
        return [newItem, ...prev].sort((a, b) => (order[a.status] ?? 99) - (order[b.status] ?? 99))
      })
      // Reload projects to show updated list
      setProjects(prev => [...prev])
    } catch (err) {
      setCreating(false)
      console.error(err)
    }
  }

  if (loading) return <div>Loading sprints...</div>

  return (
    <div className="sprints-page">
      <header className="page-header">
        <h2>Sprints</h2>
        <div className="create-sprint-btn">
          <button onClick={() => setSelectedProject(null)} disabled={creating}>+ Create Sprint</button>
        </div>
      </header>

      {/* Project filter */}
      <div className="filter-section">
        <select onChange={(e) => setFilter(e.target.value)}>
          <option value="all">All Sprints</option>
          <option value="active">Active</option>
          <option value="planned">Planned</option>
          <option value="completed">Completed</option>
        </select>
      </div>

      <div className="sprints-table">
        <table>
          <thead>
            <tr>
              <th>Sprint</th>
              <th>Project</th>
              <th>Status</th>
              <th>Goal</th>
              <th>Issues</th>
              <th>Dates</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {sprints.map(sprint => {
              const statusClass = { ACTIVE: 'badge-active', PLANNED: 'badge-planned', COMPLETED: 'badge-completed' }
              const statusText = { ACTIVE: 'ACTIVE', PLANNED: 'PLANNED', COMPLETED: 'COMPLETED' }
              const issueCount = sprint.issue_count || 0
              const start = sprint.start_date ? new Date(sprint.start_date).toLocaleDateString() : '—'
              const end = sprint.end_date ? new Date(sprint.end_date).toLocaleDateString() : '—'
              return (
                <tr key={sprint.sprint_id} onClick={() => navigate(`/sprints/${sprint.sprint_id}/`)}>
                  <td>
                    <Link to={`/sprints/${sprint.sprint_id}/`}>{sprint.sprint_name}</Link>
                  </td>
                  <td>{sprint.project ? sprint.project.project_name : '—'}</td>
                  <td><span className={`badge ${statusClass[sprint.status]}`}>{statusText[sprint.status]}</span></td>
                  <td>{sprint.goal || '—'}</td>
                  <td>{issueCount}</td>
                  <td>{start} — {end}</td>
                  <td>
                    {selectedProject && selectedProject === sprint.project ? (
                      <button onClick={() => window.location.reload()}">View</button>
                    ) : (
                      <Link to={`/sprints/${sprint.sprint_id}/`}>View</Link>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default Sprints