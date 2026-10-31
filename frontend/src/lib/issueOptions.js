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
  { value: 'P1', label: 'P1 - Fix immediately', meaning: 'Fix immediately', severity: 'Critical' },
  { value: 'P2', label: 'P2 - Fix soon', meaning: 'Fix soon', severity: 'High' },
  { value: 'P3', label: 'P3 - Fix when possible', meaning: 'Fix when possible', severity: 'Medium' },
  { value: 'P4', label: 'P4 - Low priority', meaning: 'Low priority', severity: 'Low' },
]

export const ENVIRONMENTS = ['Development', 'QA', 'Staging', 'Production']
export const BUSINESS_IMPACTS = ['Critical', 'High', 'Medium', 'Low']

// Priority badge label (matches the backend priority_label).
export function priorityLabel(code) {
  const found = PRIORITIES.find((p) => p.value === code)
  return found ? `${code}` : code
}

export function priorityMeaning(code) {
  const found = PRIORITIES.find((p) => p.value === code)
  return found ? found.meaning : code
}
