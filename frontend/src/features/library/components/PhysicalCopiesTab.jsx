import React, { useState } from 'react'

export default function PhysicalCopiesTab({
  copies = [],
  books = [],
  onAddCopy,
  onEditCopy,
  onArchiveCopy,
  onPrintBarcode,
  search,
  setSearch,
  statusFilter,
  setStatusFilter,
  bookFilter,
  setBookFilter,
}) {
  return (
    <div className="space-y-6">
      {/* Top Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex-1 flex flex-wrap gap-3 items-center w-full">
          <div className="relative min-w-[240px] flex-1">
            <input
              type="text"
              placeholder="Search by accession number, barcode, shelf..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:bg-white transition"
            />
            <svg className="w-4 h-4 text-slate-400 absolute left-3 top-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm text-slate-700 focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Statuses</option>
            <option value="AVAILABLE">Available</option>
            <option value="ISSUED">Issued</option>
            <option value="RESERVED">Reserved</option>
            <option value="LOST">Lost</option>
            <option value="DAMAGED">Damaged</option>
            <option value="MAINTENANCE">Maintenance</option>
          </select>

          {bookFilter && (
            <div className="flex items-center space-x-1 px-3 py-1.5 bg-indigo-50 text-indigo-700 rounded-xl text-xs font-semibold">
              <span>Filtered by Book</span>
              <button onClick={() => setBookFilter('')} className="ml-1 text-indigo-400 hover:text-indigo-600 font-bold">&times;</button>
            </div>
          )}
        </div>

        <button
          onClick={onAddCopy}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-xs flex items-center space-x-1 transition shrink-0"
        >
          <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          <span>Add Physical Copy</span>
        </button>
      </div>

      {/* Copies Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase tracking-wider font-semibold border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Accession No</th>
                <th className="py-3 px-4">Barcode</th>
                <th className="py-3 px-4">Book Title</th>
                <th className="py-3 px-4">Shelf Location</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Condition</th>
                <th className="py-3 px-4">Price</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-800">
              {copies.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-slate-400">
                    No physical book copies found.
                  </td>
                </tr>
              ) : (
                copies.map((copy) => {
                  let statusBadge = 'bg-slate-100 text-slate-700'
                  if (copy.status === 'AVAILABLE') statusBadge = 'bg-emerald-50 text-emerald-700'
                  else if (copy.status === 'ISSUED') statusBadge = 'bg-amber-50 text-amber-700'
                  else if (copy.status === 'RESERVED') statusBadge = 'bg-purple-50 text-purple-700'
                  else if (copy.status === 'LOST') statusBadge = 'bg-rose-50 text-rose-700'
                  else if (copy.status === 'DAMAGED') statusBadge = 'bg-red-50 text-red-700'

                  return (
                    <tr key={copy.id} className="hover:bg-slate-50/50 transition">
                      <td className="py-3 px-4 font-mono font-bold text-indigo-700">{copy.accession_number}</td>
                      <td className="py-3 px-4 font-mono text-slate-600">{copy.barcode}</td>
                      <td className="py-3 px-4 font-medium text-slate-900 max-w-xs truncate">{copy.book_title}</td>
                      <td className="py-3 px-4 text-slate-600">{copy.shelf_location || '—'}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full font-bold uppercase text-3xs ${statusBadge}`}>
                          {copy.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-slate-600">{copy.condition}</td>
                      <td className="py-3 px-4 font-mono">{copy.purchase_price ? `₹${copy.purchase_price}` : '—'}</td>
                      <td className="py-3 px-4 text-right space-x-2">
                        <button
                          onClick={() => onPrintBarcode(copy)}
                          className="px-2 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-2xs font-semibold transition"
                          title="Print Barcode Label"
                        >
                          Barcode
                        </button>
                        <button
                          onClick={() => onEditCopy(copy)}
                          className="px-2 py-1 bg-slate-50 hover:bg-indigo-50 hover:text-indigo-600 border border-slate-200 rounded-lg text-2xs font-semibold transition"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => onArchiveCopy(copy)}
                          className="px-2 py-1 bg-slate-50 hover:bg-rose-50 hover:text-rose-600 border border-slate-200 rounded-lg text-2xs font-semibold transition"
                        >
                          Archive
                        </button>
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
