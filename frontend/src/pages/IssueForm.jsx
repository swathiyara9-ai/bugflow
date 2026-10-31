/*
 * Issue form used for BOTH create (/issues/new) and edit (/issues/:id/edit).
 * The `mode` prop ("new" or "edit") changes a few things:
 *   - new : title "Create Issue"; Assign To shown to ADMIN/PM; Status locked to Open;
 *           on success, if an assignee was chosen, call the assign endpoint, then
 *           go to the issue's details page.
 *   - edit: Issue ID read-only; status and assignee shown as read-only text.
 * Field errors from the server are shown. Loads projects (and developers for the
 * assign dropdown) from the real API.
 */

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import NotAllowed from '../components/NotAllowed'
import { ISSUE_TYPES, PRIORITIES, SEVERITIES, ENVIRONMENTS, BUSINESS_IMPACTS } from '../lib/issueOptions'

const EMPTY = {
  title: '',
  description: '',
  issue_type: 'Bug',
  severity: 'High',
  priority: 'P1',
  project: '',
  component: '',
  environment: '',
  business_impact: '',
  steps_to_reproduce: '',
  expected_result: '',
  actual_result: '',
}

/*
 * One field error can be a list of messages (DRF sends {title: ["..."]}) or a
 * plain string (our own client checks). Show the first message either way.
 * (Phase 3.3 bug 1: this helper was used but never defined, so rendering ANY
 * field error threw "firstMsg is not defined" and React unmounted the whole
 * page — the blank white screen.)
 */
function firstMsg(value) {
  if (Array.isArray(value)) return value[0] || ''
  return String(value)
}

export default function IssueForm({ mode }) {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const isEdit = mode === 'edit'

  const [form, setForm] = useState(EMPTY)
  const [issue, setIssue] = useState(null) // existing issue (edit mode)
  const [projects, setProjects] = useState([])
  const [developers, setDevelopers] = useState([])
  const [assignee, setAssignee] = useState('') // create: chosen developer user_id
  const [moduleOptions, setModuleOptions] = useState([])
  const [moduleChoice, setModuleChoice] = useState('')
  const [customModule, setCustomModule] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const submittedModule = moduleChoice === '__other__' ? customModule.trim() : moduleChoice


  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(isEdit)
  const [submitting, setSubmitting] = useState(false)

  const isAdminOrPM = user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER'
  // Phase 3.3 bug 6: /issues/new is only for these three roles
  // (prd.md section 5 — a DEVELOPER reports issues by being assigned them).
  const canCreateIssue =
    user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER' || user.role === 'TESTER'

  // Load projects (always) and, for ADMIN/PM, the developer list.
  useEffect(() => {
    let alive = true
    async function loadLookups() {
      try {
        const projRes = await api.get('/projects/')
        if (alive) setProjects(projRes.data.results)
        if (isAdminOrPM) {
          const devRes = await api.get('/users/', { params: { role: 'DEVELOPER' } })
          if (alive) setDevelopers(devRes.data.results)
        }
      } catch (err) {
        if (alive) setFormError(apiErrorMessage(err, 'Could not load form options.'))
      }
    }
    loadLookups()
    return () => {
      alive = false
    }
  }, [isAdminOrPM])

  // Load module suggestions whenever the project changes. Reset the selection
  // only on a real project change (not on the initial edit load).
  const prevProjectRef = useRef(form.project)
  useEffect(() => {
    let alive = true
    if (!form.project) {
      setModuleOptions([])
      return
    }
    const projectChanged =
      !!prevProjectRef.current && prevProjectRef.current !== form.project
    if (projectChanged) {
      setModuleChoice('')
      setCustomModule('')
    }
    prevProjectRef.current = form.project

    const currentModule = form.component
    api
      .get('/issues/modules/', { params: { project: form.project } })
      .then((res) => {
        if (!alive) return
        const list = Array.isArray(res.data) ? res.data : (res.data.results || [])
        const sorted = [...list].sort()
        if (currentModule) {
          if (!sorted.includes(currentModule)) sorted.push(currentModule)
          sorted.sort()
          setModuleOptions(sorted)
          setModuleChoice(currentModule)
          // Consume the initial module so a later project change does not reuse it.
          update('component', '')
        } else {
          setModuleOptions(sorted)
        }
      })
      .catch(() => {
        if (!alive) return
        if (currentModule) {
          setModuleOptions([currentModule])
          setModuleChoice(currentModule)
          update('component', '')
        } else {
          setModuleOptions([])
        }
      })
    return () => {
      alive = false
    }
  }, [form.project]) // eslint-disable-line react-hooks/exhaustive-deps


  // In edit mode, load the issue to prefill the form.
  useEffect(() => {
    if (!isEdit) return
    let alive = true
    async function loadIssue() {
      try {
        const res = await api.get(`/issues/${id}/`)
        if (!alive) return
        setIssue(res.data)
        setForm({
          title: res.data.title || '',
          description: res.data.description || '',
          issue_type: res.data.issue_type || 'Bug',
          severity: res.data.severity || 'High',
          priority: res.data.priority || 'P1',
          project: res.data.project || '',
          component: res.data.component || '',
          environment: res.data.environment || '',
          business_impact: res.data.business_impact || '',
          steps_to_reproduce: res.data.steps_to_reproduce || '',
          expected_result: res.data.expected_result || '',
          actual_result: res.data.actual_result || '',
        })
      } catch (err) {
        if (alive) setFormError(apiErrorMessage(err, 'Could not load this issue.'))
      } finally {
        if (alive) setLoading(false)
      }
    }
    loadIssue()
    return () => {
      alive = false
    }
  }, [isEdit, id])

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }))
  }

  function validate() {
    const errors = {}
    if (!form.project) errors.project = 'Project is required.'
    if (!form.title.trim()) errors.title = 'Title is required.'
    if (!form.description.trim()) errors.description = 'Description is required.'
    if (!form.issue_type) errors.issue_type = 'Issue type is required.'
    if (!form.severity) errors.severity = 'Severity is required.'
    if (!form.priority) errors.priority = 'Priority is required.'
    if (!isEdit && !submittedModule) errors.module = 'Affected Module is required.'
    return errors
  }

  // Send only editable fields; drop blanks so the server stores NULL.
  function buildPayload() {
    const payload = {
      title: form.title.trim(),
      description: form.description.trim(),
      issue_type: form.issue_type,
      severity: form.severity,
      priority: form.priority,
      project: form.project,
    }
    const optional = [
      'environment',
      'business_impact',
      'steps_to_reproduce',
      'expected_result',
      'actual_result',
    ]
    optional.forEach((key) => {
      payload[key] = form[key].trim() === '' ? null : form[key]
    })
    payload.component = submittedModule === '' ? null : submittedModule
    return payload
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setFormError('')
    const errors = validate()
    setFieldErrors(errors)
    if (Object.keys(errors).length > 0) return

    setSubmitting(true)
    try {
      if (isEdit) {
        await api.patch(`/issues/${id}/`, buildPayload())
        navigate(`/issues/${id}`)
      } else {
        // Create. Status starts Open on the server; created_by is the user.
        const res = await api.post('/issues/', buildPayload())
        const newId = res.data.issue_id
        // If an assignee was chosen, assign it right after creating.
        if (isAdminOrPM && assignee) {
          await api.post(`/issues/${newId}/assign/`, { assigned_to: assignee })
        }
        navigate(`/issues/${newId}`)
      }
    } catch (err) {
      // Show field errors from the server when present, else the detail message.
      const data = err.response && err.response.data
      if (data && typeof data === 'object' && !data.detail) {
        setFieldErrors(data)
      }
      setFormError(apiErrorMessage(err, 'Could not save the issue.'))
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) return <div className="center-note">Loading…</div>

  // Phase 3.3 bug 6 role guards: create is for ADMIN/PM/TESTER; edit is for
  // ADMIN/PM or the TESTER who created the issue — checked here, after the
  // issue has loaded, because the creator is only known then. The API
  // re-checks all of this on the server; this page just avoids a dead end.
  if (!isEdit && !canCreateIssue) return <NotAllowed />

  if (
    isEdit &&
    issue &&
    !isAdminOrPM &&
    !(user.role === 'TESTER' && issue.created_by === user.user_id)
  ) {
    return <NotAllowed />
  }

  return (
    <div className="page">
      <h1>{isEdit ? 'Edit Issue' : 'Create Issue'}</h1>
      {formError && <div className="alert alert-error">{formError}</div>}

      <form className="card form" onSubmit={handleSubmit} noValidate>
        {isEdit && (
          <div className="form-row">
            <label>Issue ID</label>
            <input type="text" value={issue ? issue.issue_id : ''} readOnly disabled />
          </div>
        )}

        {isEdit && (
          <div className="form-row two-up">
            <div>
              <label>Status (read-only)</label>
              <input type="text" value={issue ? issue.status : ''} readOnly disabled />
            </div>
            <div>
              <label>Assignee (read-only)</label>
              <input
                type="text"
                value={issue ? issue.assigned_to_name || 'Unassigned' : ''}
                readOnly
                disabled
              />
            </div>
          </div>
        )}

        <div className="form-row">
          <label>Project *</label>
          <select value={form.project} onChange={(e) => update('project', e.target.value)}>
            <option value="">-- Select a project --</option>
            {projects.map((p) => (
              <option key={p.project_id} value={p.project_id}>
                {p.project_name} ({p.project_id})
              </option>
            ))}
          </select>
          {fieldErrors.project && <div className="field-error">{firstMsg(fieldErrors.project)}</div>}
        </div>

        <div className="form-row">
          <label>Title *</label>
          <input
            type="text"
            value={form.title}
            onChange={(e) => update('title', e.target.value)}
            placeholder="Short summary"
          />
          {fieldErrors.title && <div className="field-error">{firstMsg(fieldErrors.title)}</div>}
        </div>

        <div className="form-row">
          <label>Description *</label>
          <textarea
            rows={4}
            value={form.description}
            onChange={(e) => update('description', e.target.value)}
            placeholder="What happened?"
          />
          {fieldErrors.description && (
            <div className="field-error">{firstMsg(fieldErrors.description)}</div>
          )}
        </div>

        <div className="form-row three-up">
          <div>
            <label>Issue Type *</label>
            <select value={form.issue_type} onChange={(e) => update('issue_type', e.target.value)}>
              {ISSUE_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            {fieldErrors.issue_type && (
              <div className="field-error">{firstMsg(fieldErrors.issue_type)}</div>
            )}
          </div>
          <div>
            <label>Severity *</label>
            <select value={form.severity} onChange={(e) => update('severity', e.target.value)}>
              {SEVERITIES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            {fieldErrors.severity && (
              <div className="field-error">{firstMsg(fieldErrors.severity)}</div>
            )}
          </div>
          <div>
            <label>Priority *</label>
            <select value={form.priority} onChange={(e) => update('priority', e.target.value)}>
              {PRIORITIES.map((p) => (
                <option key={p.value} value={p.value}>
                  {p.label}
                </option>
              ))}
            </select>
            {fieldErrors.priority && (
              <div className="field-error">{firstMsg(fieldErrors.priority)}</div>
            )}
          </div>
        </div>

          <div className="form-row">
            <label>Affected Module {isEdit ? '' : '*'}</label>
            <select
              value={moduleChoice}
              onChange={(e) => setModuleChoice(e.target.value)}
              disabled={!form.project}
            >
              <option value="">Select module</option>
              {moduleOptions.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
              <option value="__other__">Other (type a new module)</option>
            </select>
            {!form.project && <div className="muted">Select a project first</div>}
            {moduleChoice === '__other__' && (
              <input
                type="text"
                maxLength={100}
                value={customModule}
                onChange={(e) => setCustomModule(e.target.value)}
                placeholder="New module name"
              />
            )}
            {(fieldErrors.module || fieldErrors.component) && (
              <div className="field-error">
                {firstMsg(fieldErrors.module || fieldErrors.component)}
              </div>
            )}
          </div>

          <div className="form-row two-up">
            <div>
              <label>Environment</label>
              <select value={form.environment} onChange={(e) => update('environment', e.target.value)}>
                <option value="">-- None --</option>
                {ENVIRONMENTS.map((e) => (
                  <option key={e} value={e}>{e}</option>
                ))}
              </select>
              {fieldErrors.environment && (
                <div className="field-error">{firstMsg(fieldErrors.environment)}</div>
              )}
            </div>
            <div>
              <label>Business Impact</label>
              <select value={form.business_impact} onChange={(e) => update('business_impact', e.target.value)}>
                <option value="">-- None --</option>
                {BUSINESS_IMPACTS.map((b) => (
                  <option key={b} value={b}>{b}</option>
                ))}
              </select>
              {fieldErrors.business_impact && (
                <div className="field-error">{firstMsg(fieldErrors.business_impact)}</div>
              )}
            </div>
          </div>

          <div className="form-row">
            <label>Steps to Reproduce</label>
            <textarea
              rows={3}
              value={form.steps_to_reproduce}
              onChange={(e) => update('steps_to_reproduce', e.target.value)}
              placeholder="Steps to reproduce..."
            />
            {fieldErrors.steps_to_reproduce && (
              <div className="field-error">{firstMsg(fieldErrors.steps_to_reproduce)}</div>
            )}
          </div>

{!isEdit && (
          <div className="form-row two-up">
            <div>
              <label>Status</label>
              {/* Locked to Open on create; only the status endpoint can change it. */}
              <input type="text" value="Open" readOnly disabled />
              <div className="muted">New issues always start as Open.</div>
            </div>
            {isAdminOrPM && (
              <div>
                {/* Assign To is shown ONLY to ADMIN and PM; the list comes from
                    /users/?role=DEVELOPER. Assigning happens right after create. */}
                <label>Assign To</label>
                <select value={assignee} onChange={(e) => setAssignee(e.target.value)}>
                  <option value="">Unassigned</option>
                  {developers.map((d) => (
                    <option key={d.user_id} value={d.user_id}>
                      {d.display_name} ({d.email})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary btn-auto" disabled={submitting}>
            {submitting ? 'Saving…' : isEdit ? 'Save Changes' : 'Create Issue'}
          </button>
          <Link className="btn btn-secondary btn-auto" to={isEdit ? `/issues/${id}` : '/issues'}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}

