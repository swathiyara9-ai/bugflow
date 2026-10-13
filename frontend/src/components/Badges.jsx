/*
 * Small badge components for priority and status (prd.md section 12).
 * Priority shows label + code, e.g. "High (P1)". Status gets a color class.
 *
 * Both colors are picked through an EXPLICIT map — the API status names
 * contain spaces ("In Progress"), so a CSS class is never built from the raw
 * text. This is the ONE shared badge component used by the issue list and the
 * issue details page (Phase 3.3 bug 3).
 */

import { priorityLabel } from '../lib/issueOptions'

// Priority code (P0-P3) -> CSS color class.
const PRIORITY_CLASS = {
  P0: 'priority-P0',
  P1: 'priority-P1',
  P2: 'priority-P2',
  P3: 'priority-P3',
}

export function PriorityBadge({ code }) {
  return <span className={`badge ${PRIORITY_CLASS[code] || ''}`}>{priorityLabel(code)}</span>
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
  return <span className={`badge ${STATUS_CLASS[status] || ''}`}>{status}</span>
}
