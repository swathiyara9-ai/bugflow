/*
 * My Tests (/my-tests, TESTER) — issues currently in Testing status, waiting
 * to be verified (prd.md section 7). The reusable issues table with the fixed
 * filter status=Testing.
 */

import IssuesTable from '../components/IssuesTable'

export default function MyTests() {
  return (
    <div className="page">
      <h1>My Tests</h1>
      <p className="muted">Issues in Testing status, waiting to be verified.</p>
      <IssuesTable fixedFilters={{ status: 'Testing' }} />
    </div>
  )
}
