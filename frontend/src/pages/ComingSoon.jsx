/*
 * Coming Soon (/coming-soon?feature=Sprints|Comments|Settings) — the
 * placeholder page for the menu items that arrive in a later milestone
 * (prd.md section 7). The feature name comes from the URL so ONE page serves
 * Sprints (PM), Comments (DEVELOPER) and Settings (ADMIN).
 */

import { Link, useSearchParams } from 'react-router-dom'

export default function ComingSoon() {
  const [searchParams] = useSearchParams()
  const feature = searchParams.get('feature') || 'This feature'

  return (
    <div className="page">
      <h1>{feature}</h1>
      <div className="card">
        <p className="coming-soon">
          {feature} is coming in a later milestone. Milestone 1 focuses on reporting,
          prioritising, assigning, fixing, testing and closing issues.
        </p>
        <Link className="btn btn-secondary btn-auto" to="/dashboard">
          Back to Dashboard
        </Link>
      </div>
    </div>
  )
}
