/*
 * SummaryCard — one dashboard "stat" tile (prd.md section 7).
 * When `to` is given the whole card is a link (e.g. the ADMIN/PM status cards
 * link to /issues?status=Open, which the Issues page reads from the URL).
 */

/*
 * SummaryCard — one dashboard "stat" tile (prd.md section 7).
 * When `to` is given the whole card is a link (e.g. the ADMIN/PM status cards
 * link to /issues?status=Open, which the Issues page reads from the URL).
 *
 * `tone` picks a color from the shared status color map (statusColors.js) and
 * colors the big number + a left border accent.
 */

import { Link } from 'react-router-dom'
import { STATUS_COLORS } from '../lib/statusColors'

export default function SummaryCard({ label, value, to, tone }) {
  const color = (tone && STATUS_COLORS[tone]) || undefined
  const inner = (
    <>
      <div className="stat-value" style={color ? { color } : undefined}>
        {value}
      </div>
      <div className="stat-label">{label}</div>
    </>
  )
  const style = color ? { borderLeft: `4px solid ${color}` } : undefined
  if (to) {
    return (
      <Link className="stat-card" to={to} style={style}>
        {inner}
      </Link>
    )
  }
  return <div className="stat-card" style={style}>{inner}</div>
}

