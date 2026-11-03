/* Backlog (/backlog) — ADMIN and PROJECT_MANAGER only.
 * Project selector (PM sees only managed projects), search box,
 * table of backlog issues with checkboxes (ID, Title, Type, Severity,
 * Priority, Module, Status), a sprint selector (PLANNED and ACTIVE sprints
 * of that project) and an "Assign to Sprint" button for the selected
 * issues; show how many were added; show server errors.
 */

import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api, { apiErrorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { PriorityBadge, SeverityBadge, StatusBadge, TypeBadge } from '../components/Badges'
import Modal from '../components/Modal'

// --- Individual table row for the backlog issue list ---
function IssueTableRow({ issue, selectedIssueIds, toggleIssue }) {
  return (
    <tr key={issue.issue_id}>
      <td>
        <input
          type="checkbox"
          checked={selectedIssueIds.has(issue.issue_id)}
          onChange={() => toggleIssue(issue.issue_id)}
        />
      </td>
      <td>{issue.issue_id}</td>
      <td>{issue.title}</td>
      <td><TypeBadge value={issue.issue_type} /></td>
      <td><SeverityBadge value={issue.severity} /></td>
      <td><PriorityBadge code={issue.priority} /></td>
      <td>{issue.module || '—'}</td>
      <td><StatusBadge status={issue.status} /></td>
    </tr>
  )
}