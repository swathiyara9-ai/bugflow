/*
 * SummaryCard — one dashboard "stat" tile (prd.md section 7).
 * When `to` is given the whole card is a link (e.g. the ADMIN/PM status cards
 * link to /issues?status=Open, which the Issues page reads from the URL).
 */

import { Link } from 'react-router-dom'

export default function SummaryCard({ label, value, to }) {
  const inner = (
    <>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </>
  )
  if (to) {
    return (
      <Link className="stat-card" to={to}>
        {inner}
      </Link>
    )
  }
  return <div className="stat-card">{inner}</div>
}
