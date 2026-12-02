import React from 'react'

import AppSelect from '@/components/ui/AppSelect'
import AppPagination from '@/components/ui/AppPagination'
export default function ReservationsTab({
  reservations = [],
  onCancelReservation,
  search,
  setSearch,
  statusFilter,
  setStatusFilter,
  page = 1,
  totalPages = 1,
  totalCount = 0,
  onPageChange,
}) {
  return (
    <div className="space-y-6">
      {/* Top Filter Bar */}
      <div className="bg-background p-4 rounded-xl border border-border shadow-xs flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex-1 flex flex-wrap gap-3 items-center w-full">
          <div className="relative min-w-[240px] flex-1">
            <input
              type="text"
              placeholder="Search by book title, borrower..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-muted/50 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring focus:bg-background transition"
            />
            <svg className="w-4 h-4 text-muted-foreground absolute left-3 top-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>

          <AppSelect
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 bg-muted/50 border border-border rounded-xl text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring"
          >
            <option value="">All Statuses</option>
            <option value="PENDING">Pending in Queue</option>
            <option value="AVAILABLE_FOR_COLLECTION">Ready for Collection</option>
            <option value="FULFILLED">Fulfilled</option>
            <option value="CANCELLED">Cancelled</option>
            <option value="EXPIRED">Expired</option>
          </AppSelect>
        </div>
      </div>

      {/* Reservations Table */}
      <div className="bg-background border border-border rounded-xl shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-muted/50 text-muted-foreground uppercase tracking-wider font-semibold border-b border-border">
              <tr>
                <th className="py-3 px-4">Queue Pos</th>
                <th className="py-3 px-4">Book Title</th>
                <th className="py-3 px-4">Borrower</th>
                <th className="py-3 px-4">Reserved Date</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Held Copy</th>
                <th className="py-3 px-4">Collection Deadline</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-foreground">
              {reservations.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-muted-foreground">
                    No book reservations found in queue.
                  </td>
                </tr>
              ) : (
                reservations.map((res) => {
                  let badge = 'bg-muted text-muted-foreground'
                  if (res.status === 'AVAILABLE_FOR_COLLECTION') badge = 'bg-primary/10 text-primary font-bold animate-pulse'
                  else if (res.status === 'PENDING') badge = 'bg-amber-50 text-amber-700'
                  else if (res.status === 'FULFILLED') badge = 'bg-blue-50 text-blue-700'
                  else if (res.status === 'EXPIRED') badge = 'bg-rose-50 text-rose-700'
                  else if (res.status === 'CANCELLED') badge = 'bg-muted text-muted-foreground'

                  return (
                    <tr key={res.id} className="hover:bg-muted/50 transition">
                      <td className="py-3 px-4 font-mono font-bold text-foreground">#{res.queue_position}</td>
                      <td className="py-3 px-4 font-medium text-foreground max-w-xs truncate">{res.book_title}</td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-foreground">{res.borrower_name}</div>
                        <div className="text-3xs text-muted-foreground font-mono">{res.borrower_identifier}</div>
                      </td>
                      <td className="py-3 px-4 text-muted-foreground">{new Date(res.reserved_at).toLocaleDateString()}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full uppercase text-3xs font-bold ${badge}`}>
                          {res.status === 'AVAILABLE_FOR_COLLECTION' ? 'Ready for Pickup' : res.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-primary font-medium">
                        {res.held_copy_accession || '—'}
                      </td>
                      <td className="py-3 px-4 text-muted-foreground">
                        {res.collection_deadline ? new Date(res.collection_deadline).toLocaleString() : '—'}
                      </td>
                      <td className="py-3 px-4 text-right">
                        {['PENDING', 'AVAILABLE_FOR_COLLECTION'].includes(res.status) && (
                          <button
                            onClick={() => onCancelReservation(res)}
                            className="px-2 py-1 bg-muted/50 hover:bg-rose-50 hover:text-rose-600 border border-border rounded-lg text-2xs font-semibold transition"
                          >
                            Cancel
                          </button>
                        )}
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {onPageChange && totalPages > 0 && (
        <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs">
          <AppPagination
            page={page}
            totalPages={totalPages}
            totalCount={totalCount}
            onPageChange={onPageChange}
          />
        </div>
      )}
    </div>
  )
}
