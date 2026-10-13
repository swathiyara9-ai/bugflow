/*
 * Charts — the only two charts in BugFlow, both built with recharts
 * (the approved chart library, architecture.md section 8):
 *
 *   DonutChart   a ring with the total in the middle + a legend
 *                (dashboard status donut, reports "Issues by Type" donut)
 *   CountBarChart horizontal bars with one color per status
 *                (reports "Issues by Status")
 *
 * Colors are picked through explicit maps, never from the raw text, because
 * status names contain spaces ("In Progress") — same rule as Badges.jsx.
 */

import {
  Bar,
  BarChart,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

// Status name -> color (matches the badge colors in styles.css).
export const STATUS_COLORS = {
  Open: '#f97316',
  'In Progress': '#2563eb',
  Testing: '#8b5cf6',
  Resolved: '#22c55e',
  Closed: '#9ca3af',
}

// One color per issue type, in the model's order.
const TYPE_COLORS = ['#2563eb', '#8b5cf6', '#f97316', '#0ea5e9', '#64748b']

/*
 * DonutChart — data is [{name, value}]; `total` is drawn in the middle.
 * With a total of 0 we show an empty note instead of an empty ring.
 */
export function DonutChart({ data, total, height = 260 }) {
  if (!total) {
    return <div className="empty-state chart-empty">Nothing to chart yet</div>
  }
  return (
    <div className="donut-wrap" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            innerRadius="62%"
            outerRadius="90%"
            paddingAngle={2}
          >
            {data.map((entry, index) => (
              <Cell key={entry.name} fill={STATUS_COLORS[entry.name] || TYPE_COLORS[index % TYPE_COLORS.length]} />
            ))}
          </Pie>
          <Tooltip />
          <Legend layout="vertical" verticalAlign="middle" align="right" wrapperStyle={{ fontSize: 13 }} />
        </PieChart>
      </ResponsiveContainer>
      {/* The total in the middle of the ring. */}
      <div className="donut-center">{total}</div>
    </div>
  )
}

/*
 * CountBarChart — data is [{name, count}]; one bar per status with its color.
 */
export function CountBarChart({ data, height = 260 }) {
  if (data.every((row) => !row.count)) {
    return <div className="empty-state chart-empty">Nothing to chart yet</div>
  }
  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 24, bottom: 8, left: 8 }}>
          <XAxis type="number" allowDecimals={false} />
          <YAxis type="category" dataKey="name" width={90} tick={{ fontSize: 13 }} />
          <Tooltip />
          <Bar dataKey="count" radius={[0, 6, 6, 0]}>
            {data.map((entry) => (
              <Cell key={entry.name} fill={STATUS_COLORS[entry.name] || '#2563eb'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
