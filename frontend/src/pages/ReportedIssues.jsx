/*
 * Reported Issues (/reported-issues, TESTER) — issues I created.
 * The reusable issues table with the fixed filter created_by=me.
 */

import IssuesTable from '../components/IssuesTable'

export default function ReportedIssues() {
  return (
    <div className="page">
      <h1>Reported Issues</h1>
      <p className="muted">Issues you reported.</p>
      <IssuesTable fixedFilters={{ created_by: 'me' }} />
    </div>
  )
}
