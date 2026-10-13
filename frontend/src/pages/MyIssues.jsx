/*
 * My Issues (/my-issues, DEVELOPER) — issues assigned to me.
 * The same reusable issues table, with a fixed server-side filter
 * assigned_to=me plus the All / Open / In Progress / Resolved tabs and a
 * search box (prd.md section 12).
 */

import IssuesTable from '../components/IssuesTable'

export default function MyIssues() {
  return (
    <div className="page">
      <h1>My Issues</h1>
      <p className="muted">Issues assigned to you.</p>
      <IssuesTable
        fixedFilters={{ assigned_to: 'me' }}
        statusTabs={['All', 'Open', 'In Progress', 'Resolved']}
        showSearch
      />
    </div>
  )
}
