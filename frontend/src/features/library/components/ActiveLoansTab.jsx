import React, { useState } from 'react'

export default function ActiveLoansTab({
  loans = [],
  onRenewLoan,
  onReturnLoan,
  search,
  setSearch,
  statusFilter,
  setStatusFilter,
}) {
  return (
    <div className="space-y-6">
      {/* Top Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex-1 flex flex-wrap gap-3 items-center w-full">
          <div className="relative min-w-[240px] flex-1">
            <input
              type="text"
              placeholder="Search by book title, accession number, borrower..."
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
            <option value="">All Loans</option>
            <option value="ACTIVE">Active Loans</option>
            <option value="RETURNED">Returned Loans</option>
          </select>
        </div>
      </div>

      {/* Loans Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase tracking-wider font-semibold border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Accession</th>
                <th className="py-3 px-4">Book Title</th>
                <th className="py-3 px-4">Borrower</th>
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Issue Date</th>
                <th className="py-3 px-4">Due Date</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-800">
              {loans.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-slate-400">
                    No circulation loans found.
                  </td>
                </tr>
              ) : (
                loans.map((loan) => {
                  const isOverdue = loan.is_overdue
                  let badge = 'bg-slate-100 text-slate-600'
                  if (loan.status === 'RETURNED') badge = 'bg-emerald-50 text-emerald-700'
                  else if (isOverdue) badge = 'bg-rose-50 text-rose-700 font-bold'
                  else if (loan.status === 'ACTIVE') badge = 'bg-indigo-50 text-indigo-700'

                  return (
                    <tr key={loan.id} className="hover:bg-slate-50/50 transition">
                      <td className="py-3 px-4 font-mono font-bold text-indigo-700">{loan.accession_number}</td>
                      <td className="py-3 px-4 font-medium text-slate-900 max-w-xs truncate">{loan.book_title}</td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-slate-900">{loan.borrower_name}</div>
                        <div className="text-3xs text-slate-400 font-mono">{loan.borrower_identifier}</div>
                      </td>
                      <td className="py-3 px-4 text-slate-600 uppercase text-3xs font-semibold">{loan.borrower_type}</td>
                      <td className="py-3 px-4 text-slate-600">{new Date(loan.issue_date).toLocaleDateString()}</td>
                      <td className={`py-3 px-4 font-medium ${isOverdue ? 'text-red-600 font-bold' : 'text-slate-800'}`}>
                        {new Date(loan.due_date).toLocaleDateString()}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full uppercase text-3xs font-bold ${badge}`}>
                          {loan.status === 'ACTIVE' && isOverdue ? 'Overdue' : loan.status}
                        </span>
                        {loan.renewal_count > 0 && (
                          <span className="ml-1 text-3xs text-slate-400">({loan.renewal_count} ren)</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right space-x-2">
                        {loan.status === 'ACTIVE' && (
                          <>
                            <button
                              onClick={() => onRenewLoan(loan)}
                              className="px-2 py-1 bg-slate-50 hover:bg-indigo-50 hover:text-indigo-600 border border-slate-200 rounded-lg text-2xs font-semibold transition"
                            >
                              Renew
                            </button>
                            <button
                              onClick={() => onReturnLoan(loan)}
                              className="px-2 py-1 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 rounded-lg text-2xs font-semibold transition"
                            >
                              Return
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
