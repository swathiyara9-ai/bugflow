/*
 * Issues (/issues) — the full issue list (Phase 4.3).
 * The table itself lives in the ONE reusable components/IssuesTable, which
 * reads search / filters / page from the URL query string. This page adds the
 * heading and the "+ Create Issue" button (ADMIN, PM, TESTER only — a
 * DEVELOPER is assigned issues instead, prd.md section 5).
 */

import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import IssuesTable from '../components/IssuesTable'

export default function Issues() {
  const { user } = useAuth()
  const canCreate =
    user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER' || user.role === 'TESTER'

  return (
    <div className="page">
      <div className="page-head">
        <h1>Issues</h1>
        {canCreate && (
          <Link className="btn btn-primary btn-auto" to="/issues/new">
            + Create Issue
          </Link>
        )}
      </div>
      <IssuesTable showFilterBar showSearch />
    </div>
  )
}
