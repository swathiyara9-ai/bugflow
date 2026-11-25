/*
 * Charts — visualization components built with recharts (architecture.md section 8):
 *
 *   DonutChart       a ring with the total in the middle + a legend
 *   StatusPieChart   pie chart for issue status distribution (M3.4)
 *   CountBarChart    horizontal bars with one color per status
 *   SeverityBarChart vertical bar chart for severity-wise issues (M3.4)
 *   LineChart        monthly defect trends line chart (M3.4)
 *
 * Colors are picked through explicit maps, never from raw text, because
 * status names contain spaces ("In Progress").
 */

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Label,
  Legend,
  Line,
  LineChart as RechartsLineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { STATUS_COLORS } from '../lib/statusColors'
export { STATUS_COLORS }

// One color per issue type, in the model's order.
const TYPE_COLORS = ['#2563eb', '#8b5cf6', '#f97316', '#0ea5e9', '#64748b']

// Severity color palette (M3.4)
export const SEVERITY_COLORS = {
  Critical: '#dc2626',
  High: '#ea580c',
  Medium: '#eab308',
  Low: '#3b82f6',
}

/*
 * DonutChart — data is [{name, value}]; `total` is drawn in the middle.
 */
export function DonutChart({ data, total, height = 260 }) {
  if (!total) {
    return <div className="empty-state chart-empty">Nothing to chart yet</div>
  }
  const totalText = String(total)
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
              <Cell
                key={entry.name}
                fill={STATUS_COLORS[entry.name] || TYPE_COLORS[index % TYPE_COLORS.length]}
              />
            ))}
            <Label
              value={totalText}
              position="center"
              dy={-10}
              style={{ fontSize: totalText.length > 3 ? 24 : 30, fontWeight: 800, fill: '#0f2244' }}
            />
            <Label
              value="Total"
              position="center"
              dy={16}
              style={{ fontSize: 13, fontWeight: 600, fill: '#6b7280' }}
            />
          </Pie>
          <Tooltip />
          <Legend layout="vertical" verticalAlign="middle" align="right" wrapperStyle={{ fontSize: 13 }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

/*
 * StatusPieChart — solid pie chart for issue status distribution (M3.4)
 * data is [{name, value}] derived from server data.
 */
export function StatusPieChart({ data, height = 260 }) {
  if (!data || data.length === 0 || data.every((row) => !row.value)) {
    return <div className="empty-state chart-empty">Nothing to chart yet</div>
  }
  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="50%"
            outerRadius="80%"
            paddingAngle={2}
          >
            {data.map((entry) => (
              <Cell
                key={entry.name}
                fill={STATUS_COLORS[entry.name] || '#2563eb'}
              />
            ))}
          </Pie>
          <Tooltip />
          <Legend layout="vertical" verticalAlign="middle" align="right" wrapperStyle={{ fontSize: 13 }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

/*
 * CountBarChart — data is [{name, count}]; horizontal bars with colors.
 */
export function CountBarChart({ data, height = 260 }) {
  if (!data || data.every((row) => !row.count)) {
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

/*
 * SeverityBarChart — vertical bar chart for severity breakdown (M3.4).
 * data is [{name, count}] derived from server data.
 */
export function SeverityBarChart({ data, height = 260 }) {
  if (!data || data.length === 0 || data.every((row) => !row.count)) {
    return <div className="empty-state chart-empty">Nothing to chart yet</div>
  }
  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 12, right: 24, bottom: 8, left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
          <XAxis dataKey="name" tick={{ fontSize: 12 }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
          <Tooltip />
          <Bar dataKey="count" name="Issues" radius={[4, 4, 0, 0]}>
            {data.map((entry) => (
              <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name] || '#2563eb'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

/*
 * LineChart — monthly defect trends line chart (M3.4).
 * recharts Line / LineChart / Tooltip / XAxis / YAxis / ResponsiveContainer.
 * data is [{month, created, resolved}] or [{month, count}].
 */
export function LineChart({ data, height = 280 }) {
  if (!data || data.length === 0 || data.every((row) => !row.created && !row.count && !row.resolved)) {
    return <div className="empty-state chart-empty">Nothing to chart yet</div>
  }
  const hasCreated = data.some((row) => row.created !== undefined || row.count !== undefined)
  const hasResolved = data.some((row) => row.resolved !== undefined)

  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <RechartsLineChart data={data} margin={{ top: 12, right: 24, bottom: 8, left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
          <XAxis dataKey="month" tick={{ fontSize: 12 }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 13 }} />
          {hasCreated && (
            <Line
              type="monotone"
              dataKey={data[0]?.created !== undefined ? 'created' : 'count'}
              name="Created"
              stroke="#ef4444"
              strokeWidth={2}
              dot={{ r: 3 }}
              activeDot={{ r: 6 }}
            />
          )}
          {hasResolved && (
            <Line
              type="monotone"
              dataKey="resolved"
              name="Resolved"
              stroke="#10b981"
              strokeWidth={2}
              dot={{ r: 3 }}
              activeDot={{ r: 6 }}
            />
          )}
        </RechartsLineChart>
      </ResponsiveContainer>
    </div>
  )
}
