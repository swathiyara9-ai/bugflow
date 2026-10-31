/*
 * Small badge components for priority and status (prd.md section 12).
 * Priority shows label + code, e.g. "High (P1)". Status gets a color class.
 *
 * Both colors are picked through an EXPLICIT map — the API status names
 * contain spaces ("In Progress"), so a CSS class is never built from the raw
 * text. This is the ONE shared badge component used by the issue list and the
 * issue details page (Phase 3.3 bug 3).
 */

import { priorityLabel, priorityMeaning } from '../lib/issueOptions'
import { STATUS_COLORS } from '../lib/statusColors'

// Priority code (P1-P4) -> CSS color class.
const PRIORITY_CLASS = {
  P1: 'priority-P1',
  P2: 'priority-P2',
  P3: 'priority-P3',
  P4: 'priority-P4',
}

export function PriorityBadge({ code }) {
  return (
    <span className={`badge ${PRIORITY_CLASS[code] || ''}`} title={priorityMeaning(code)}>
      {code}
    </span>
  )
}

// Severity name -> CSS color class.
const SEVERITY_CLASS = {
  Critical: 'severity-critical',
  High: 'severity-high',
  Medium: 'severity-medium',
  Low: 'severity-low',
}

export function SeverityBadge({ value }) {
  return <span className={`badge ${SEVERITY_CLASS[value] || ''}`}>{value}</span>
}

// Issue type -> CSS color class.
const TYPE_CLASS = {
  Bug: 'type-bug',
  'Feature Request': 'type-feature',
  Enhancement: 'type-enhancement',
  'Support Ticket': 'type-support',
  'Technical Debt': 'type-debt',
}

export function TypeBadge({ value }) {
  return <span className={`badge ${TYPE_CLASS[value] || ''}`}>{value}</span>
}

// Status name -> CSS color class. Open red/orange, In Progress blue,
// Testing purple, Resolved green, Closed gray.
const STATUS_CLASS = {
  Open: 'status-open',
  'In Progress': 'status-inprogress',
  Testing: 'status-testing',
  Resolved: 'status-resolved',
  Closed: 'status-closed',
}

export function StatusBadge({ status }) {
  const color = STATUS_COLORS[status]
  return (
    <span
      className={`badge ${STATUS_CLASS[status] || ''}`}
      style={color ? { color } : undefined}
    >
      {status}
    </span>
  )
}
