import React from 'react'

export default function LostDamagedTab({
  incidents = [],
  onOpenReportModal,
  onOpenResolveModal,
  search,
  setSearch,
  incidentTypeFilter,
  setIncidentTypeFilter,
}) {
  return (
    <div className="space-y-6">
      {/* Top Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex-1 flex flex-wrap gap-3 items-center w-full">
          <div className="relative min-w-[240px] flex-1">
            <input
              type="text"
              placeholder="Search by book title, accession number, reason..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:bg-white transition"
            />
            <svg className="w-4 h-4 text-slate-400 absolute left-3 top-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>

          <select
            value={incidentTypeFilter}
            onChange={(e) => setIncidentTypeFilter(e.target.value)}
            className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm text-slate-700 focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Incidents</option>
            <option value="LOST">Lost Copies</option>
            <option value="DAMAGED">Damaged Copies</option>
          </select>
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
      <div className="bg-white border border-slate-200 rounded-xl shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase tracking-wider font-semibold border-b border-slate-200">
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
            <tbody className="divide-y divide-slate-100 text-slate-800">
              {incidents.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-slate-400">
                    No lost or damaged copy incidents recorded.
                  </td>
                </tr>
              ) : (
                incidents.map((inc) => (
                  <tr key={inc.id} className="hover:bg-slate-50/50 transition">
                    <td className="py-3 px-4 font-mono font-bold text-slate-700">{inc.accession_number}</td>
                    <td className="py-3 px-4 font-medium text-slate-900 max-w-xs truncate">{inc.book_title}</td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded-full uppercase text-3xs font-bold ${
                        inc.incident_type === 'LOST' ? 'bg-rose-50 text-rose-700' : 'bg-orange-50 text-orange-700'
                      }`}>
                        {inc.incident_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-700 font-medium">{inc.responsible_borrower_name || '—'}</td>
                    <td className="py-3 px-4 text-slate-600">{new Date(inc.reported_date).toLocaleDateString()}</td>
                    <td className="py-3 px-4 text-slate-600 max-w-xs truncate">{inc.reason || '—'}</td>
                    <td className="py-3 px-4">
                      {inc.is_resolved ? (
                        <span className="px-2 py-0.5 rounded-full text-3xs font-bold bg-emerald-50 text-emerald-700">
                          Resolved ({inc.resolution_type})
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full text-3xs font-bold bg-red-50 text-red-700">
                          Unresolved
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right">
                      {!inc.is_resolved && (
                        <button
                          onClick={() => onOpenResolveModal(inc)}
                          className="px-2.5 py-1 bg-slate-100 hover:bg-indigo-50 hover:text-indigo-600 text-slate-700 rounded-lg text-2xs font-semibold transition"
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
    </div>
  )
}
