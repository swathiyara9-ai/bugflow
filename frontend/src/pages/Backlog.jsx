/*
 * Backlog (/backlog)
 * ADMIN and PROJECT_MANAGER only.
 *
 * Features:
 * - Project filtering
 * - Search by issue ID or title
 * - Paginated backlog issue list
 * - Multi-select issues
 * - Select a planned or active sprint
 * - Assign selected issues to a sprint
 */

import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import {
    PriorityBadge,
    SeverityBadge,
    StatusBadge,
    TypeBadge,
} from '../components/Badges'

function IssueTableRow({ issue, selected, onToggle }) {
    return (
        <tr key={issue.issue_id}>
            <td>
                <input
                    type="checkbox"
                    checked={selected}
                    onChange={() => onToggle(issue.issue_id)}
                />
            </td>
            <td>{issue.issue_id}</td>
            <td>{issue.title}</td>
            <td><TypeBadge value={issue.issue_type} /></td>
            <td><SeverityBadge value={issue.severity} /></td>
            <td><PriorityBadge code={issue.priority} /></td>
            <td>{issue.module || '—'}</td>
            <td><StatusBadge status={issue.status} /></td>
        </tr>
    )
}

export default function Backlog() {
    const { user } = useAuth()
    const [searchParams, setSearchParams] = useSearchParams()

    const [projects, setProjects] = useState([])
    const [issues, setIssues] = useState([])
    const [sprints, setSprints] = useState([])

    const [loading, setLoading] = useState(true)
    const [sprintLoading, setSprintLoading] = useState(false)
    const [error, setError] = useState('')
    const [success, setSuccess] = useState('')

    const [search, setSearch] = useState('')
    const [selectedIssueIds, setSelectedIssueIds] = useState(new Set())
    const [selectedSprint, setSelectedSprint] = useState('')
    const [assigning, setAssigning] = useState(false)

    const [count, setCount] = useState(0)
    const [nextPage, setNextPage] = useState(false)
    const [previousPage, setPreviousPage] = useState(false)

    const projectId = searchParams.get('project') || ''
    const page = Number(searchParams.get('page') || 1)

    const loadProjects = useCallback(async () => {
        try {
            const response = await api.get('/projects/')
            const payload = response.data
            const list = Array.isArray(payload)
                ? payload
                : payload.results ?? []

            const visibleProjects =
                user.role === 'PROJECT_MANAGER'
                    ? list.filter(
                        (project) =>
                            project.project_manager_id === user.user_id
                    )
                    : list

            setProjects(visibleProjects)
        } catch (err) {
            setError(apiErrorMessage(err, 'Could not load projects.'))
        }
    }, [user.role, user.user_id])

    const loadBacklog = useCallback(async () => {
        setLoading(true)
        setError('')

        try {
            const params = new URLSearchParams()

            if (projectId) params.set('project', projectId)
            if (search.trim()) params.set('search', search.trim())
            params.set('page', String(page))

            const response = await api.get(`/backlog/?${params.toString()}`)
            const payload = response.data

            setIssues(
                Array.isArray(payload) ? payload : payload.results ?? []
            )
            setCount(payload.count ?? payload.length ?? 0)
            setNextPage(Boolean(payload.next))
            setPreviousPage(Boolean(payload.previous))
            setSelectedIssueIds(new Set())
        } catch (err) {
            setError(apiErrorMessage(err, 'Could not load backlog issues.'))
            setIssues([])
        } finally {
            setLoading(false)
        }
    }, [projectId, search, page])

    const loadSprints = useCallback(async () => {
        if (!projectId) {
            setSprints([])
            setSelectedSprint('')
            return
        }

        setSprintLoading(true)

        try {
            const response = await api.get(
                `/sprints/?project=${encodeURIComponent(projectId)}`
            )

            const payload = response.data
            const list = Array.isArray(payload)
                ? payload
                : payload.results ?? []

            const availableSprints = list.filter(
                (sprint) =>
                    sprint.status === 'PLANNED' ||
                    sprint.status === 'ACTIVE'
            )

            setSprints(availableSprints)
            setSelectedSprint('')
        } catch (err) {
            setSprints([])
            setError(apiErrorMessage(err, 'Could not load sprints.'))
        } finally {
            setSprintLoading(false)
        }
    }, [projectId])

    useEffect(() => {
        loadProjects()
    }, [loadProjects])

    useEffect(() => {
        loadBacklog()
    }, [loadBacklog])

    useEffect(() => {
        loadSprints()
    }, [loadSprints])

    const toggleIssue = (issueId) => {
        setSelectedIssueIds((previous) => {
            const updated = new Set(previous)

            if (updated.has(issueId)) {
                updated.delete(issueId)
            } else {
                updated.add(issueId)
            }

            return updated
        })
    }

    const toggleAll = () => {
        if (selectedIssueIds.size === issues.length) {
            setSelectedIssueIds(new Set())
        } else {
            setSelectedIssueIds(
                new Set(issues.map((issue) => issue.issue_id))
            )
        }
    }

    const handleProjectChange = (value) => {
        const params = new URLSearchParams(searchParams)

        if (value) {
            params.set('project', value)
        } else {
            params.delete('project')
        }

        params.delete('page')
        setSearchParams(params)
        setSelectedIssueIds(new Set())
        setSelectedSprint('')
        setSuccess('')
    }

    const handleSearch = (event) => {
        event.preventDefault()

        const params = new URLSearchParams(searchParams)
        params.delete('page')
        setSearchParams(params)
        setSelectedIssueIds(new Set())
    }

    const handleAssign = async () => {
        if (!selectedSprint) {
            setError('Please select a sprint.')
            return
        }

        if (selectedIssueIds.size === 0) {
            setError('Please select at least one issue.')
            return
        }

        setAssigning(true)
        setError('')
        setSuccess('')

        try {
            const issueIds = Array.from(selectedIssueIds)

            const response = await api.post(
                `/sprints/${selectedSprint}/assign-issues/`,
                { issue_ids: issueIds }
            )

            setSuccess(
                response.data.detail ||
                `Successfully assigned ${issueIds.length} issue(s).`
            )

            setSelectedIssueIds(new Set())
            await loadBacklog()
        } catch (err) {
            setError(
                apiErrorMessage(err, 'Could not assign issues to the sprint.')
            )
        } finally {
            setAssigning(false)
        }
    }

    if (user.role !== 'ADMIN' && user.role !== 'PROJECT_MANAGER') {
        return (
            <div className="page center-screen">
                <div className="alert alert-error">
                    You do not have permission to view the backlog.
                </div>
            </div>
        )
    }

    return (
        <div className="page">
            <div className="page-head">
                <h1>Product Backlog</h1>
            </div>

            {error && (
                <div className="alert alert-error">
                    {error}
                    <button
                        type="button"
                        className="btn btn-secondary btn-auto"
                        onClick={() => setError('')}
                    >
                        Dismiss
                    </button>
                </div>
            )}

            {success && (
                <div className="alert alert-success">
                    {success}
                    <button
                        type="button"
                        className="btn btn-secondary btn-auto"
                        onClick={() => setSuccess('')}
                    >
                        Dismiss
                    </button>
                </div>
            )}

            <div className="card filter-bar">
                <div className="form-row">
                    <label>Project</label>
                    <select
                        value={projectId}
                        onChange={(event) =>
                            handleProjectChange(event.target.value)
                        }
                    >
                        <option value="">All projects</option>
                        {projects.map((project) => (
                            <option
                                key={project.project_id}
                                value={project.project_id}
                            >
                                {project.project_name}
                            </option>
                        ))}
                    </select>
                </div>

                <form onSubmit={handleSearch}>
                    <div className="form-row">
                        <label>Search issues</label>
                        <input
                            type="text"
                            value={search}
                            onChange={(event) => setSearch(event.target.value)}
                            placeholder="Search by issue ID or title"
                        />
                        <button
                            type="submit"
                            className="btn btn-primary btn-auto"
                        >
                            Search
                        </button>
                    </div>
                </form>
            </div>

            <div className="card">
                <div className="page-head">
                    <h2>Backlog Issues ({count})</h2>
                    <span className="muted">
                        {selectedIssueIds.size} selected
                    </span>
                </div>

                {loading ? (
                    <p className="center-screen">Loading backlog...</p>
                ) : issues.length === 0 ? (
                    <div className="empty">
                        <p>No backlog issues found.</p>
                    </div>
                ) : (
                    <>
                        <div style={{ overflowX: 'auto' }}>
                            <table>
                                <thead>
                                    <tr>
                                        <th>
                                            <input
                                                type="checkbox"
                                                checked={
                                                    issues.length > 0 &&
                                                    selectedIssueIds.size === issues.length
                                                }
                                                onChange={toggleAll}
                                            />
                                        </th>
                                        <th>Issue ID</th>
                                        <th>Title</th>
                                        <th>Type</th>
                                        <th>Severity</th>
                                        <th>Priority</th>
                                        <th>Module</th>
                                        <th>Status</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    {issues.map((issue) => (
                                        <IssueTableRow
                                            key={issue.issue_id}
                                            issue={issue}
                                            selected={selectedIssueIds.has(issue.issue_id)}
                                            onToggle={toggleIssue}
                                        />
                                    ))}
                                </tbody>
                            </table>
                        </div>

                        <div className="modal-actions">
                            <button
                                type="button"
                                className="btn btn-secondary btn-auto"
                                disabled={!previousPage}
                                onClick={() => {
                                    const params = new URLSearchParams(searchParams)
                                    params.set('page', String(Math.max(1, page - 1)))
                                    setSearchParams(params)
                                }}
                            >
                                Previous
                            </button>

                            <span className="muted">Page {page}</span>

                            <button
                                type="button"
                                className="btn btn-secondary btn-auto"
                                disabled={!nextPage}
                                onClick={() => {
                                    const params = new URLSearchParams(searchParams)
                                    params.set('page', String(page + 1))
                                    setSearchParams(params)
                                }}
                            >
                                Next
                            </button>
                        </div>
                    </>
                )}
            </div>

            <div className="card">
                <h2>Assign Issues to Sprint</h2>

                {!projectId && (
                    <p className="muted">
                        Select a project first to view its available sprints.
                    </p>
                )}

                <div className="form-row">
                    <label>Sprint</label>
                    <select
                        value={selectedSprint}
                        onChange={(event) => setSelectedSprint(event.target.value)}
                        disabled={!projectId || sprintLoading || sprints.length === 0}
                    >
                        <option value="">
                            {sprintLoading
                                ? 'Loading sprints...'
                                : 'Select a sprint'}
                        </option>

                        {sprints.map((sprint) => (
                            <option
                                key={sprint.sprint_id}
                                value={sprint.sprint_id}
                            >
                                {sprint.sprint_name} ({sprint.status})
                            </option>
                        ))}
                    </select>
                </div>

                {projectId && !sprintLoading && sprints.length === 0 && (
                    <p className="muted">
                        No planned or active sprints are available for this project.
                    </p>
                )}

                <button
                    type="button"
                    className="btn btn-primary"
                    disabled={
                        assigning ||
                        !selectedSprint ||
                        selectedIssueIds.size === 0
                    }
                    onClick={handleAssign}
                >
                    {assigning
                        ? 'Assigning...'
                        : `Assign ${selectedIssueIds.size} Selected Issue(s)`}
                </button>
            </div>
        </div>
    )
}