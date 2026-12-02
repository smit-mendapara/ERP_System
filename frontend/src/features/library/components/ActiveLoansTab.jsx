import React, { useState } from 'react'

import AppSelect from '@/components/ui/AppSelect'
import AppPagination from '@/components/ui/AppPagination'
export default function ActiveLoansTab({
  loans = [],
  onRenewLoan,
  onReturnLoan,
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
              placeholder="Search by book title, accession number, borrower..."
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
            <option value="">All Loans</option>
            <option value="ACTIVE">Active Loans</option>
            <option value="RETURNED">Returned Loans</option>
          </AppSelect>
        </div>
      </div>

      {/* Loans Table */}
      <div className="bg-background border border-border rounded-xl shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-muted/50 text-muted-foreground uppercase tracking-wider font-semibold border-b border-border">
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
            <tbody className="divide-y divide-slate-100 text-foreground">
              {loans.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-muted-foreground">
                    No circulation loans found.
                  </td>
                </tr>
              ) : (
                loans.map((loan) => {
                  const isOverdue = loan.is_overdue
                  let badge = 'bg-muted text-muted-foreground'
                  if (loan.status === 'RETURNED') badge = 'bg-primary/10 text-primary'
                  else if (isOverdue) badge = 'bg-rose-50 text-rose-700 font-bold'
                  else if (loan.status === 'ACTIVE') badge = 'bg-primary/10 text-primary'

                  return (
                    <tr key={loan.id} className="hover:bg-muted/50 transition">
                      <td className="py-3 px-4 font-mono font-bold text-primary">{loan.accession_number}</td>
                      <td className="py-3 px-4 font-medium text-foreground max-w-xs truncate">{loan.book_title}</td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-foreground">{loan.borrower_name}</div>
                        <div className="text-3xs text-muted-foreground font-mono">{loan.borrower_identifier}</div>
                      </td>
                      <td className="py-3 px-4 text-muted-foreground uppercase text-3xs font-semibold">{loan.borrower_type}</td>
                      <td className="py-3 px-4 text-muted-foreground">{new Date(loan.issue_date).toLocaleDateString()}</td>
                      <td className={`py-3 px-4 font-medium ${isOverdue ? 'text-destructive font-bold' : 'text-foreground'}`}>
                        {new Date(loan.due_date).toLocaleDateString()}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full uppercase text-3xs font-bold ${badge}`}>
                          {loan.status === 'ACTIVE' && isOverdue ? 'Overdue' : loan.status}
                        </span>
                        {loan.renewal_count > 0 && (
                          <span className="ml-1 text-3xs text-muted-foreground">({loan.renewal_count} ren)</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right space-x-2">
                        {loan.status === 'ACTIVE' && (
                          <>
                            <button
                              onClick={() => onRenewLoan(loan)}
                              className="px-2 py-1 bg-muted/50 hover:bg-primary/10 hover:text-primary border border-border rounded-lg text-2xs font-semibold transition"
                            >
                              Renew
                            </button>
                            <button
                              onClick={() => onReturnLoan(loan)}
                              className="px-2 py-1 bg-primary/10 hover:bg-primary/15 text-primary rounded-lg text-2xs font-semibold transition"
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
