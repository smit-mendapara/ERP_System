import React, { useState } from 'react'

export default function FinesTab({
  fines = [],
  onOpenPaymentModal,
  onOpenWaiverModal,
  search,
  setSearch,
  statusFilter,
  setStatusFilter,
  outstandingOnly,
  setOutstandingOnly,
}) {
  return (
    <div className="space-y-6">
      {/* Top Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex-1 flex flex-wrap gap-3 items-center w-full">
          <div className="relative min-w-[240px] flex-1">
            <input
              type="text"
              placeholder="Search by book title, accession, borrower..."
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
            <option value="">All Fine Statuses</option>
            <option value="PENDING">Pending (Unpaid)</option>
            <option value="PARTIALLY_PAID">Partially Paid</option>
            <option value="PAID">Fully Paid</option>
            <option value="WAIVED">Fully Waived</option>
          </select>

          <label className="flex items-center space-x-2 text-sm text-slate-600 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={outstandingOnly}
              onChange={(e) => setOutstandingOnly(e.target.checked)}
              className="rounded-sm text-indigo-600 focus:ring-indigo-500 h-4 w-4"
            />
            <span>Outstanding Balance Only</span>
          </label>
        </div>
      </div>

      {/* Fines Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase tracking-wider font-semibold border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Accession</th>
                <th className="py-3 px-4">Book Title</th>
                <th className="py-3 px-4">Borrower</th>
                <th className="py-3 px-4">Days Overdue</th>
                <th className="py-3 px-4">Assessed</th>
                <th className="py-3 px-4">Waived</th>
                <th className="py-3 px-4">Paid</th>
                <th className="py-3 px-4">Balance</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-800">
              {fines.length === 0 ? (
                <tr>
                  <td colSpan="10" className="py-8 text-center text-slate-400">
                    No fine records found.
                  </td>
                </tr>
              ) : (
                fines.map((fine) => {
                  let badge = 'bg-slate-100 text-slate-600'
                  if (fine.status === 'PAID') badge = 'bg-emerald-50 text-emerald-700'
                  else if (fine.status === 'PENDING') badge = 'bg-rose-50 text-rose-700 font-bold'
                  else if (fine.status === 'PARTIALLY_PAID') badge = 'bg-amber-50 text-amber-700 font-bold'
                  else if (fine.status === 'WAIVED') badge = 'bg-purple-50 text-purple-700'

                  const hasBalance = parseFloat(fine.balance_amount) > 0

                  return (
                    <tr key={fine.id} className="hover:bg-slate-50/50 transition">
                      <td className="py-3 px-4 font-mono font-bold text-indigo-700">{fine.accession_number}</td>
                      <td className="py-3 px-4 font-medium text-slate-900 max-w-xs truncate">{fine.book_title}</td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-slate-900">{fine.borrower_name}</div>
                        <div className="text-3xs text-slate-400 font-mono">{fine.borrower_identifier}</div>
                      </td>
                      <td className="py-3 px-4 text-slate-600 font-mono">{fine.overdue_days} days</td>
                      <td className="py-3 px-4 font-mono font-semibold text-slate-800">₹{fine.assessed_amount}</td>
                      <td className="py-3 px-4 font-mono text-purple-700">₹{fine.waived_amount}</td>
                      <td className="py-3 px-4 font-mono text-emerald-700 font-medium">₹{fine.paid_amount}</td>
                      <td className="py-3 px-4 font-mono font-bold text-red-600">₹{fine.balance_amount}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full uppercase text-3xs font-bold ${badge}`}>
                          {fine.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right space-x-2">
                        {hasBalance && (
                          <>
                            <button
                              onClick={() => onOpenPaymentModal(fine)}
                              className="px-2.5 py-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 rounded-lg text-2xs font-semibold transition"
                            >
                              Pay
                            </button>
                            <button
                              onClick={() => onOpenWaiverModal(fine)}
                              className="px-2.5 py-1 bg-slate-50 hover:bg-purple-50 hover:text-purple-700 border border-slate-200 rounded-lg text-2xs font-semibold transition"
                            >
                              Waive
                            </button>
                          </>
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
    </div>
  )
}
