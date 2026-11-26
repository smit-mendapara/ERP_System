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
    { label: 'Reserved / Held', value: metrics.reserved_copies, color: 'text-purple-600', bg: 'bg-purple-50', tab: 'reservations' },
    { label: 'Lost Copies', value: metrics.lost_copies, color: 'text-rose-600', bg: 'bg-rose-50', tab: 'lost-damaged' },
    { label: 'Damaged Copies', value: metrics.damaged_copies, color: 'text-orange-600', bg: 'bg-orange-50', tab: 'lost-damaged' },
    { label: 'Overdue Loans', value: metrics.overdue_loans_count, color: 'text-destructive', bg: 'bg-destructive/10', tab: 'loans' },
    { label: 'Outstanding Fines', value: `₹${metrics.outstanding_fines || 0}`, color: 'text-destructive', bg: 'bg-destructive/10', tab: 'fines' },
    { label: 'Pending Reservations', value: metrics.pending_reservations_count, color: 'text-primary', bg: 'bg-primary/10', tab: 'reservations' },
  ]

  return (
    <div className="space-y-6">
      {/* Metric Cards Grid */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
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

      {/* Quick Actions & Recent Circulations */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Quick Actions */}
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-3">
          <h3 className="text-base font-bold text-foreground flex items-center">
            <svg className="w-5 h-5 mr-2 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
            Quick Actions
          </h3>
          <div className="grid grid-cols-1 gap-2 pt-2">
            <button
              onClick={() => onNavigateTab('issue-return')}
              className="w-full text-left px-4 py-3 bg-primary/10 hover:bg-primary/15 text-primary rounded-xl font-medium text-sm transition flex items-center justify-between"
            >
              <span>Circulation: Fast Issue & Return (Barcode)</span>
              <span className="text-xs text-indigo-500">&rarr;</span>
            </button>
            <button
              onClick={() => onNavigateTab('catalogue')}
              className="w-full text-left px-4 py-3 bg-muted/50 hover:bg-muted text-foreground rounded-xl font-medium text-sm transition flex items-center justify-between"
            >
              <span>Catalogue: Add New Book Title</span>
              <span className="text-xs text-muted-foreground">&rarr;</span>
            </button>
            <button
              onClick={() => onNavigateTab('stock-verification')}
              className="w-full text-left px-4 py-3 bg-muted/50 hover:bg-muted text-foreground rounded-xl font-medium text-sm transition flex items-center justify-between"
            >
              <span>Audit: Physical Stock Verification Session</span>
              <span className="text-xs text-muted-foreground">&rarr;</span>
            </button>
            <button
              onClick={() => onNavigateTab('reports')}
              className="w-full text-left px-4 py-3 bg-muted/50 hover:bg-muted text-foreground rounded-xl font-medium text-sm transition flex items-center justify-between"
            >
              <span>Reports: Export Circulation & Fines (CSV)</span>
              <span className="text-xs text-muted-foreground">&rarr;</span>
            </button>
          </div>
        </div>

        {/* Recently Issued Books */}
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-foreground">Recently Issued Books</h3>
            <button
              onClick={() => onNavigateTab('loans')}
              className="text-xs text-primary hover:text-primary font-semibold"
            >
              View All
            </button>
          </div>
          {metrics.recent_issues?.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">No recent issues.</p>
          ) : (
            <div className="space-y-3">
              {metrics.recent_issues?.map((loan) => (
                <div key={loan.id} className="p-3 bg-muted/50 rounded-xl text-xs space-y-1 border border-border">
                  <div className="font-semibold text-foreground truncate">{loan.book_title}</div>
                  <div className="flex justify-between text-muted-foreground">
                    <span>To: {loan.borrower_name}</span>
                    <span className="font-mono text-primary font-medium">{loan.accession_number}</span>
                  </div>
                  <div className="text-muted-foreground">Due: {new Date(loan.due_date).toLocaleDateString()}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Overdue Books Requiring Attention */}
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-foreground flex items-center">
              <span className="w-2.5 h-2.5 rounded-full bg-red-500 inline-block mr-2"></span>
              Overdue Loans
            </h3>
            <button
              onClick={() => onNavigateTab('loans')}
              className="text-xs text-destructive hover:text-red-800 font-semibold"
            >
              View All
            </button>
          </div>
          {metrics.overdue_loans?.length === 0 ? (
            <div className="text-sm text-primary bg-primary/10 rounded-xl p-4 text-center">
              ✓ No overdue loans requiring attention!
            </div>
          ) : (
            <div className="space-y-3">
              {metrics.overdue_loans?.map((loan) => (
                <div key={loan.id} className="p-3 bg-destructive/10/50 rounded-xl text-xs space-y-1 border border-red-100">
                  <div className="font-semibold text-foreground truncate">{loan.book_title}</div>
                  <div className="flex justify-between text-muted-foreground">
                    <span>Borrower: {loan.borrower_name}</span>
                    <span className="font-mono text-destructive font-bold">{loan.accession_number}</span>
                  </div>
                  <div className="text-destructive font-semibold">
                    Past Due: {new Date(loan.due_date).toLocaleDateString()}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
