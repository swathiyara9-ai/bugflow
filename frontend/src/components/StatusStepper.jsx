/* StatusStepper.jsx
 * A horizontal stepper showing the issue lifecycle:
 * Open -> In Progress -> Testing -> Resolved -> Closed
 * Highlights the current status and marks earlier ones as done.
 * Props: currentStatus (string), onStatusChange (callback)
 */

import React from 'react'

const statuses = ['Open', 'In Progress', 'Testing', 'Resolved', 'Closed']

const StatusStepper = ({ currentStatus, onStatusChange }) => {
  return (
    <div className="status-stepper" role="tablist" aria-label="Issue status lifecycle">
      {statuses.map((status, index) => (
        <div
          key={status}
          className={`step ${status === currentStatus ? 'current' : index < statuses.indexOf(currentStatus) ? 'done' : ''}`}
          role="tab"
          aria-controls={`step-panel-${status}`}
          aria-selected={status === currentStatus || index < statuses.indexOf(currentStatus)}
          onClick={() => onStatusChange(status)}
        >
          <span>{status}</span>
        </div>
      ))}
    </div>
  )
}

export default StatusStepper