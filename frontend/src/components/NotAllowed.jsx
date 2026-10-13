/*
 * NotAllowed — shown when a logged-in user opens a page their role may not
 * use (Phase 3.3 bug 6). Always a clear message plus a link back to Issues,
 * never a blank page.
 *
 * Remember: hiding the page is only convenience. The API re-checks the role
 * on the server (rules.md section 5).
 */

import { Link } from 'react-router-dom'

export default function NotAllowed() {
  return (
    <div className="page">
      <h1>You are not allowed to do this</h1>
      <div className="alert alert-error">
        Your role does not have permission for this page. If you think this is a
        mistake, ask an administrator.
      </div>
      <Link className="btn btn-secondary btn-auto" to="/issues">
        Back to Issues
      </Link>
    </div>
  )
}