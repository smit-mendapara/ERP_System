import React from 'react'

import AppSelect from '@/components/ui/AppSelect'
import AppPagination from '@/components/ui/AppPagination'
export default function LostDamagedTab({
  incidents = [],
  onOpenReportModal,
  onOpenResolveModal,
  search,
  setSearch,
  incidentTypeFilter,
  setIncidentTypeFilter,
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
              placeholder="Search by book title, accession number, reason..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-muted/50 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring focus:bg-background transition"
            />
            <svg className="w-4 h-4 text-muted-foreground absolute left-3 top-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>

          <AppSelect
            value={incidentTypeFilter}
            onChange={(e) => setIncidentTypeFilter(e.target.value)}
            className="px-3 py-2 bg-muted/50 border border-border rounded-xl text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring"
          >
            <option value="">All Incidents</option>
            <option value="LOST">Lost Copies</option>
            <option value="DAMAGED">Damaged Copies</option>
          </AppSelect>
        </div>

        <button
          onClick={onOpenReportModal}
          className="px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-xl text-sm font-semibold shadow-xs flex items-center space-x-1 transition shrink-0"
        >
          <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <span>Record Lost / Damaged Copy</span>
        </button>
      </div>

      {/* Incidents Table */}
      <div className="bg-background border border-border rounded-xl shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-muted/50 text-muted-foreground uppercase tracking-wider font-semibold border-b border-border">
              <tr>
                <th className="py-3 px-4">Accession</th>
                <th className="py-3 px-4">Book Title</th>
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Responsible Borrower</th>
                <th className="py-3 px-4">Reported Date</th>
                <th className="py-3 px-4">Reason / Circumstances</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-foreground">
              {incidents.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-muted-foreground">
                    No lost or damaged copy incidents recorded.
                  </td>
                </tr>
              ) : (
                incidents.map((inc) => (
                  <tr key={inc.id} className="hover:bg-muted/50 transition">
                    <td className="py-3 px-4 font-mono font-bold text-foreground">{inc.accession_number}</td>
                    <td className="py-3 px-4 font-medium text-foreground max-w-xs truncate">{inc.book_title}</td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded-full uppercase text-3xs font-bold ${
                        inc.incident_type === 'LOST' ? 'bg-rose-50 text-rose-700' : 'bg-orange-50 text-orange-700'
                      }`}>
                        {inc.incident_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-foreground font-medium">{inc.responsible_borrower_name || '—'}</td>
                    <td className="py-3 px-4 text-muted-foreground">{new Date(inc.reported_date).toLocaleDateString()}</td>
                    <td className="py-3 px-4 text-muted-foreground max-w-xs truncate">{inc.reason || '—'}</td>
                    <td className="py-3 px-4">
                      {inc.is_resolved ? (
                        <span className="px-2 py-0.5 rounded-full text-3xs font-bold bg-primary/10 text-primary">
                          Resolved ({inc.resolution_type})
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full text-3xs font-bold bg-destructive/10 text-destructive">
                          Unresolved
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right">
                      {!inc.is_resolved && (
                        <button
                          onClick={() => onOpenResolveModal(inc)}
                          className="px-2.5 py-1 bg-muted hover:bg-primary/10 hover:text-primary text-foreground rounded-lg text-2xs font-semibold transition"
                        >
                          Resolve Incident
                        </button>
                      )}
                    </td>
                  </tr>
                ))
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
