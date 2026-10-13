/*
 * Shared dropdown constants for the issue screens (create/edit forms).
 *
 * The status-workflow helper (allowedNextStatuses) no longer lives here —
 * it moved to src/utils/statusRules.js so there is ONE copy of the rules
 * (rules.md section 4: business rules live in one place each).
 */

// Dropdown choices (must match the backend model choices).
export const ISSUE_TYPES = [
  'Bug',
  'Feature Request',
  'Enhancement',
  'Support Ticket',
  'Technical Debt',
]
export const SEVERITIES = ['Critical', 'High', 'Medium', 'Low']
export const PRIORITIES = [
  { value: 'P0', label: 'Critical (P0)' },
  { value: 'P1', label: 'High (P1)' },
  { value: 'P2', label: 'Medium (P2)' },
  { value: 'P3', label: 'Low (P3)' },
]

// Priority badge label (matches the backend priority_label).
export function priorityLabel(code) {
  const found = PRIORITIES.find((p) => p.value === code)
  return found ? `${found.label.split(' (')[0]} (${code})` : code
}
