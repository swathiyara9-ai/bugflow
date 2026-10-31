/* Shared status color map (Bug M2.2 bug 3).
   ONE source of truth for the colors used by StatusBadge, SummaryCard and
   the chart slices/legend dots. Keys are status names plus "Total" (dark navy). */
export const STATUS_COLORS = {
  Open: '#f97316',
  'In Progress': '#2563eb',
  Testing: '#8b5cf6',
  Resolved: '#22c55e',
  Closed: '#9ca3af',
  Total: '#0f2244',
}

export default STATUS_COLORS
