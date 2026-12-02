import React, { useState } from 'react'

import AppSelect from '@/components/ui/AppSelect'
import AppPagination from '@/components/ui/AppPagination'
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
              placeholder="Search by book title, accession, borrower..."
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
            <option value="">All Fine Statuses</option>
            <option value="PENDING">Pending (Unpaid)</option>
            <option value="PARTIALLY_PAID">Partially Paid</option>
            <option value="PAID">Fully Paid</option>
            <option value="WAIVED">Fully Waived</option>
          </AppSelect>

          <label className="flex items-center space-x-2 text-sm text-muted-foreground cursor-pointer select-none">
            <input
              type="checkbox"
              checked={outstandingOnly}
              onChange={(e) => setOutstandingOnly(e.target.checked)}
              className="rounded-sm text-primary focus:ring-ring h-4 w-4"
            />
            <span>Outstanding Balance Only</span>
          </label>
        </div>
      </div>

      {/* Fines Table */}
      <div className="bg-background border border-border rounded-xl shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-muted/50 text-muted-foreground uppercase tracking-wider font-semibold border-b border-border">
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
            <tbody className="divide-y divide-slate-100 text-foreground">
              {fines.length === 0 ? (
                <tr>
                  <td colSpan="10" className="py-8 text-center text-muted-foreground">
                    No fine records found.
                  </td>
                </tr>
              ) : (
                fines.map((fine) => {
                  let badge = 'bg-muted text-muted-foreground'
                  if (fine.status === 'PAID') badge = 'bg-primary/10 text-primary'
                  else if (fine.status === 'PENDING') badge = 'bg-rose-50 text-rose-700 font-bold'
                  else if (fine.status === 'PARTIALLY_PAID') badge = 'bg-amber-50 text-amber-700 font-bold'
                  else if (fine.status === 'WAIVED') badge = 'bg-purple-50 text-purple-700'

                  const hasBalance = parseFloat(fine.balance_amount) > 0

                  return (
                    <tr key={fine.id} className="hover:bg-muted/50 transition">
                      <td className="py-3 px-4 font-mono font-bold text-primary">{fine.accession_number}</td>
                      <td className="py-3 px-4 font-medium text-foreground max-w-xs truncate">{fine.book_title}</td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-foreground">{fine.borrower_name}</div>
                        <div className="text-3xs text-muted-foreground font-mono">{fine.borrower_identifier}</div>
                      </td>
                      <td className="py-3 px-4 text-muted-foreground font-mono">{fine.overdue_days} days</td>
                      <td className="py-3 px-4 font-mono font-semibold text-foreground">₹{fine.assessed_amount}</td>
                      <td className="py-3 px-4 font-mono text-purple-700">₹{fine.waived_amount}</td>
                      <td className="py-3 px-4 font-mono text-primary font-medium">₹{fine.paid_amount}</td>
                      <td className="py-3 px-4 font-mono font-bold text-destructive">₹{fine.balance_amount}</td>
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
                              className="px-2.5 py-1 bg-primary/10 hover:bg-primary/15 text-primary rounded-lg text-2xs font-semibold transition"
                            >
                              Pay
                            </button>
                            <button
                              onClick={() => onOpenWaiverModal(fine)}
                              className="px-2.5 py-1 bg-muted/50 hover:bg-purple-50 hover:text-purple-700 border border-border rounded-lg text-2xs font-semibold transition"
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
