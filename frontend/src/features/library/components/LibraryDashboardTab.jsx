import React from 'react'

export default function LibraryDashboardTab({ metrics, onNavigateTab }) {
  if (!metrics) {
    return (
      <div className="py-12 text-center text-muted-foreground">
        <div className="h-8 w-8 border-2 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-2"></div>
        <p className="text-sm">Loading library metrics...</p>
      </div>
    )
  }

  const statCards = [
    { label: 'Total Titles', value: metrics.total_titles, color: 'text-primary', bg: 'bg-primary/10', tab: 'catalogue' },
    { label: 'Total Copies', value: metrics.total_copies, color: 'text-blue-600', bg: 'bg-blue-50', tab: 'copies' },
    { label: 'Available Copies', value: metrics.available_copies, color: 'text-primary', bg: 'bg-primary/10', tab: 'copies' },
    { label: 'Issued Copies', value: metrics.issued_copies, color: 'text-amber-600', bg: 'bg-amber-50', tab: 'loans' },
    { label: 'Lost Copies', value: metrics.lost_copies, color: 'text-rose-600', bg: 'bg-rose-50', tab: 'lost-damaged' },
    { label: 'Damaged Copies', value: metrics.damaged_copies, color: 'text-orange-600', bg: 'bg-orange-50', tab: 'lost-damaged' },
    { label: 'Outstanding Fines', value: `₹${metrics.outstanding_fines || 0}`, color: 'text-destructive', bg: 'bg-destructive/10', tab: 'fines' },
  ]

  return (
    <div className="space-y-6">
      {/* Metric Cards Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
        {statCards.map((card, idx) => (
          <div
            key={idx}
            onClick={() => onNavigateTab(card.tab)}
            className="p-4 bg-background border border-border rounded-xl shadow-xs hover:border-primary/30 hover:shadow-sm transition cursor-pointer"
          >
            <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">{card.label}</p>
            <div className="mt-2 flex items-baseline justify-between">
              <span className={`text-2xl font-bold tracking-tight ${card.color}`}>{card.value}</span>
              <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${card.bg} ${card.color}`}>View</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
