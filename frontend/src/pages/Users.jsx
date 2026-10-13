/*
 * Users (/users, ADMIN only) — Phase 4.2.
 * A read-only table of every user with a role dropdown that PATCHes the user
 * immediately (PATCH /api/users/{id}/, the admin-only endpoint from Phase
 * 2.2). There is intentionally NO "Add User" form here — creating accounts
 * happens through registration; changing roles is the admin's job
 * (prd.md section 5). Pagination comes from the API (20/page).
 */

import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'

// The four roles from prd.md section 5 (only an ADMIN may pick one).
const ROLES = ['ADMIN', 'PROJECT_MANAGER', 'DEVELOPER', 'TESTER']

export default function Users() {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = parseInt(searchParams.get('page') || '1', 10)

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [savingId, setSavingId] = useState(null) // user being PATCHed
  const [rowError, setRowError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.get('/users/', { params: { page } })
      setData(res.data)
    } catch (err) {
      setError(apiErrorMessage(err, 'Could not load users.'))
    } finally {
      setLoading(false)
    }
  }, [page])

  useEffect(() => {
    load()
  }, [load])

  function goToPage(next) {
    const params = new URLSearchParams(searchParams)
    params.set('page', String(next))
    setSearchParams(params)
  }

  // Changing the dropdown immediately saves the new role (ADMIN-only API).
  async function changeRole(user, role) {
    setSavingId(user.user_id)
    setRowError('')
    try {
      await api.patch(`/users/${user.user_id}/`, { role })
      setData((prev) => ({
        ...prev,
        results: prev.results.map((row) =>
          row.user_id === user.user_id ? { ...row, role } : row,
        ),
      }))
    } catch (err) {
      setRowError(apiErrorMessage(err, 'Could not change the role.'))
    } finally {
      setSavingId(null)
    }
  }

  const results = data ? data.results : []
  const count = data ? data.count : 0
  const from = count === 0 ? 0 : (page - 1) * 20 + 1
  const to = count === 0 ? 0 : Math.min(page * 20, count)

  return (
    <div className="page">
      <h1>Users</h1>

      {loading && <div className="center-note">Loading…</div>}
      {error && <div className="alert alert-error">{error}</div>}
      {rowError && <div className="alert alert-error">{rowError}</div>}

      {!loading && !error && results.length === 0 && (
        <div className="empty-state">No users found</div>
      )}

      {!loading && !error && results.length > 0 && (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Active</th>
                </tr>
              </thead>
              <tbody>
                {results.map((row) => (
                  <tr key={row.user_id}>
                    <td>{row.display_name}</td>
                    <td>{row.email}</td>
                    <td>
                      <select
                        value={row.role}
                        disabled={savingId === row.user_id}
                        onChange={(e) => changeRole(row, e.target.value)}
                        aria-label={`Role of ${row.display_name}`}
                      >
                        {ROLES.map((role) => (
                          <option key={role} value={role}>
                            {role}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>{row.is_active ? 'Yes' : 'No'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pager">
            <span>
              Showing {from}–{to} of {count} users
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
