import { useEffect, useRef, useState } from 'react'
import api from '../api/client'

const OTHER = '__other__'

export default function ModuleCombobox({ value, onChange, project, error }) {
  const [modules, setModules] = useState([])
  const [choice, setChoice] = useState('')
  const [other, setOther] = useState('')

  const prevProjectRef = useRef(project)
  const hasMountedRef = useRef(false)

  // Load modules whenever project changes; reset selection on a real change.
  useEffect(() => {
    let alive = true
    const projectChanged =
      hasMountedRef.current &&
      !!prevProjectRef.current &&
      prevProjectRef.current !== project

    if (projectChanged) {
      setChoice('')
      setOther('')
      onChange('')
    }
    prevProjectRef.current = project
    hasMountedRef.current = true

    async function load() {
      if (!project) {
        setModules([])
        return
      }
      try {
        const res = await api.get('/issues/modules/', { params: { project } })
        const list = Array.isArray(res.data) ? res.data : (res.data.results || [])
        if (alive) setModules([...list].sort())
      } catch {
        if (alive) setModules([])
      }
    }
    load()
    return () => {
      alive = false
    }
  }, [project]) // eslint-disable-line react-hooks/exhaustive-deps

  // Keep the current module visible in edit mode even if it is not in the list.
  const options =
    !value || modules.includes(value) ? modules : [...modules, value].sort()

  // Sync internal choice/other with the external value.
  useEffect(() => {
    if (!value) {
      if (choice !== OTHER) setChoice('')
      setOther('')
      return
    }
    if (options.includes(value)) {
      setChoice(value)
    } else {
      setChoice(OTHER)
      setOther(value)
    }
  }, [value, options]) // eslint-disable-line react-hooks/exhaustive-deps

  const msg = Array.isArray(error) ? error[0] : error

  if (!project) {
    return (
      <div>
        <select disabled>
          <option>Select module</option>
        </select>
        <div className="muted">Select a project first</div>
        {msg && <div className="field-error">{msg}</div>}
      </div>
    )
  }

  return (
    <div>
      <select
        value={choice}
        onChange={(e) => {
          const v = e.target.value
          setChoice(v)
          if (v === OTHER) onChange(other)
          else onChange(v)
        }}
      >
        <option value="">Select module</option>
        {options.map((m) => (
          <option key={m} value={m}>
            {m}
          </option>
        ))}
        <option value={OTHER}>Other (type a new module)</option>
      </select>
      {choice === OTHER && (
        <input
          type="text"
          maxLength={100}
          value={other}
          onChange={(e) => {
            const v = e.target.value
            setOther(v)
            onChange(v)
          }}
          placeholder="New module name"
        />
      )}
      {msg && <div className="field-error">{msg}</div>}
    </div>
  )
}
