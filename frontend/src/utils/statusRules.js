/*
 * allowedNextStatuses(role, status, assignedToMe) — the ONE frontend helper
 * that decides which statuses may be offered next on the Issue Details page
 * (Phase 3.3 bug 4).
 *
 * It MIRROWS prd.md section 6 and the backend can_change_status() in
 * issues/services.py. Role strings ("PROJECT_MANAGER", "DEVELOPER", ...) and
 * status strings ("In Progress", ...) must match the API exactly — the API
 * returns the status name (state_name) and the user's role verbatim.
 *
 * Hiding options in the UI is only convenience. The API is still the real
 * security (rules.md section 5): it answers 400/403 for anything not allowed.
 *
 * Rules:
 *   DEVELOPER         only on issues assigned to them (assignedToMe):
 *                        Open -> ["In Progress"], In Progress -> ["Testing"]
 *   TESTER            only Testing -> ["Resolved", "In Progress"]
 *   ADMIN / PM        any allowed workflow step (see below)
 *   anything else     []
 */
export function allowedNextStatuses(role, status, assignedToMe) {
  // DEVELOPER: two steps, and only on their own assigned issue.
  if (role === 'DEVELOPER') {
    if (!assignedToMe) return []
    if (status === 'Open') return ['In Progress']
    if (status === 'In Progress') return ['Testing']
    return []
  }

  // TESTER: verifies the fix (or sends it back).
  if (role === 'TESTER') {
    if (status === 'Testing') return ['Resolved', 'In Progress']
    return []
  }

  // ADMIN and PROJECT_MANAGER: any step of the workflow, including closing.
  if (role === 'ADMIN' || role === 'PROJECT_MANAGER') {
    if (status === 'Open') return ['In Progress']
    if (status === 'In Progress') return ['Testing']
    if (status === 'Testing') return ['Resolved', 'In Progress']
    if (status === 'Resolved') return ['Closed']
    return [] // Closed has no next step
  }

  return []
}