import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { promotionsApi } from '../api/promotionsApi'

import AppSelect from '@/components/ui/AppSelect'
export default function PromotionHistoryPage() {
  const [historyList, setHistoryList] = useState([])
  const [academicYears, setAcademicYears] = useState([])
  const [totalCount, setTotalCount] = useState(0)
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize] = useState(25)

  // Filters
  const [search, setSearch] = useState('')
  const [sourceYear, setSourceYear] = useState('')
  const [destinationYear, setDestinationYear] = useState('')
  const [decision, setDecision] = useState('')
  const [actionType, setActionType] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')

  const [isLoading, setIsLoading] = useState(true)
  const [isExporting, setIsExporting] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    promotionsApi.getAcademicYears().then(setAcademicYears).catch(console.error)
  }, [])

  useEffect(() => {
    loadHistory()
  }, [currentPage, sourceYear, destinationYear, decision, actionType, dateFrom, dateTo])

  const loadHistory = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const params = {
        page: currentPage,
        page_size: pageSize,
        search: search.trim() || undefined,
        source_academic_year: sourceYear || undefined,
        destination_academic_year: destinationYear || undefined,
        decision: decision || undefined,
        action_type: actionType || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      }
      const data = await promotionsApi.getPromotionHistory(params)
      setHistoryList(data.results || data)
      setTotalCount(data.count || (data.results || data).length)
    } catch (err) {
      console.error(err)
      setError('Failed to load promotion history records.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSearchSubmit = (e) => {
    e.preventDefault()
    setCurrentPage(1)
    loadHistory()
  }

  const handleResetFilters = () => {
    setSearch('')
    setSourceYear('')
    setDestinationYear('')
    setDecision('')
    setActionType('')
    setDateFrom('')
    setDateTo('')
    setCurrentPage(1)
  }

  const handleExportCsv = async () => {
    setIsExporting(true)
    try {
      const params = {
        search: search.trim() || undefined,
        source_academic_year: sourceYear || undefined,
        destination_academic_year: destinationYear || undefined,
        decision: decision || undefined,
        action_type: actionType || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      }
      const blob = await promotionsApi.exportPromotionHistoryCsv(params)
      const url = window.URL.createObjectURL(new Blob([blob]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `promotion_audit_history_${new Date().toISOString().split('T')[0]}.csv`)
      document.body.appendChild(link)
      link.click()
      link.parentNode.removeChild(link)
    } catch (err) {
      console.error(err)
      alert('Failed to export promotion history CSV.')
    } finally {
      setIsExporting(false)
    }
  }

  const totalPages = Math.ceil(totalCount / pageSize) || 1

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center space-x-2 text-xs text-muted-foreground">
        <Link to="/promotions" className="hover:text-foreground transition flex items-center">
          &larr; Return to Promotion Dashboard
        </Link>
        <span>/</span>
        <span className="text-foreground font-medium">Permanent Promotion History</span>
      </div>

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground flex items-center">
            Promotion Decision History & Audit Trail
          </h1>
          <p className="text-xs text-muted-foreground mt-1">
            Permanent, append-only chronological log of all initial confirmations and subsequent decision adjustments
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={handleExportCsv}
            disabled={isExporting}
            className="px-4 py-2 text-xs font-semibold text-foreground bg-background hover:bg-muted/50 border border-border rounded-xl shadow-2xs transition flex items-center"
          >
            <svg className="w-4 h-4 mr-1.5 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            {isExporting ? 'Exporting...' : 'Export to CSV'}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-destructive/10 border border-destructive/30 rounded-xl text-xs text-destructive">
          {error}
        </div>
      )}

      {/* Filter Bar */}
      <div className="bg-background rounded-2xl border border-border shadow-2xs p-4 space-y-3">
        <form onSubmit={handleSearchSubmit} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="lg:col-span-2">
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Search Keywords</label>
            <div className="relative">
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search student name, admission number, reason..."
                className="w-full pl-8 pr-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
              />
              <svg className="w-4 h-4 text-muted-foreground absolute left-2.5 top-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Source Academic Year</label>
            <AppSelect
              value={sourceYear}
              onChange={(e) => {
                setSourceYear(e.target.value)
                setCurrentPage(1)
              }}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            >
              <option value="">All Source Years</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name}
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Destination Academic Year</label>
            <AppSelect
              value={destinationYear}
              onChange={(e) => {
                setDestinationYear(e.target.value)
                setCurrentPage(1)
              }}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            >
              <option value="">All Destination Years</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name}
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Action Type</label>
            <AppSelect
              value={actionType}
              onChange={(e) => {
                setActionType(e.target.value)
                setCurrentPage(1)
              }}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            >
              <option value="">All Action Types</option>
              <option value="INITIAL_CONFIRMATION">Initial Confirmation</option>
              <option value="POST_PROMOTION_CHANGE">Post-Promotion Change</option>
            </AppSelect>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Placement Outcome</label>
            <AppSelect
              value={decision}
              onChange={(e) => {
                setDecision(e.target.value)
                setCurrentPage(1)
              }}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            >
              <option value="">All Outcomes</option>
              <option value="PROMOTED">Promoted</option>
              <option value="RETAINED">Retained</option>
              <option value="TRANSFERRED_OUT">Transferred Out</option>
              <option value="WITHDRAWN">Withdrawn</option>
            </AppSelect>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Date From</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => {
                setDateFrom(e.target.value)
                setCurrentPage(1)
              }}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            />
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-muted-foreground mb-1">Date To</label>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => {
                setDateTo(e.target.value)
                setCurrentPage(1)
              }}
              className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            />
          </div>
        </form>

        <div className="flex items-center justify-between pt-1">
          <button
            type="button"
            onClick={handleResetFilters}
            className="text-xs text-muted-foreground hover:text-foreground underline"
          >
            Clear All Filters
          </button>
          <button
            type="button"
            onClick={handleSearchSubmit}
            className="px-3 py-1 text-xs font-semibold text-white bg-slate-800 hover:bg-slate-900 rounded-lg shadow-2xs transition"
          >
            Apply Filters
          </button>
        </div>
      </div>

      {/* History Table */}
      <div className="bg-background rounded-2xl border border-border shadow-2xs overflow-hidden">
        <div className="px-5 py-3 border-b border-border flex items-center justify-between text-xs text-muted-foreground">
          <span>
            Total audit records: <strong>{totalCount}</strong>
          </span>
          <span>
            Page {currentPage} of {totalPages}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs text-left">
            <thead className="bg-muted/50 text-foreground font-semibold uppercase tracking-wider text-[11px]">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Action Type</th>
                <th className="px-4 py-3">Student</th>
                <th className="px-4 py-3">Source Placement</th>
                <th className="px-4 py-3">New Outcome & Destination</th>
                <th className="px-4 py-3">Previous State</th>
                <th className="px-4 py-3">Justification Reason</th>
                <th className="px-4 py-3">Logged By</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-background">
              {historyList.map((entry) => {
                const isChange = entry.action_type === 'POST_PROMOTION_CHANGE'
                return (
                  <tr key={entry.id} className="hover:bg-muted/50 transition">
                    <td className="px-4 py-3 font-mono text-muted-foreground whitespace-nowrap">
                      {new Date(entry.created_at).toLocaleString()}
                    </td>

                    <td className="px-4 py-3">
                      <span
                        className={`inline-block px-2.5 py-1 rounded-full text-[10px] font-bold ${
                          isChange
                            ? 'bg-amber-100 text-amber-800 border border-amber-200'
                            : 'bg-primary/15 text-primary border border-primary/30'
                        }`}
                      >
                        {isChange ? 'Post-Promotion Change' : 'Initial Confirmation'}
                      </span>
                    </td>

                    <td className="px-4 py-3">
                      <p className="font-bold text-foreground">{entry.student_name}</p>
                      <p className="font-mono text-muted-foreground text-[11px]">{entry.admission_number}</p>
                    </td>

                    <td className="px-4 py-3">
                      <p className="text-foreground font-medium">
                        {entry.source_class_name} - {entry.source_section_name}
                      </p>
                      <p className="text-muted-foreground text-[11px]">{entry.source_academic_year_name}</p>
                    </td>

                    <td className="px-4 py-3">
                      <span
                        className={`inline-block px-2 py-0.5 rounded text-[11px] font-bold mr-1 ${
                          entry.new_decision === 'PROMOTED'
                            ? 'bg-primary/15 text-primary'
                            : entry.new_decision === 'RETAINED'
                            ? 'bg-blue-100 text-blue-800'
                            : entry.new_decision === 'TRANSFERRED_OUT'
                            ? 'bg-purple-100 text-purple-800'
                            : 'bg-rose-100 text-rose-800'
                        }`}
                      >
                        {entry.new_decision}
                      </span>
                      {entry.new_destination && (
                        <p className="text-muted-foreground font-medium text-[11px] mt-0.5">{entry.new_destination}</p>
                      )}
                      <p className="text-muted-foreground text-[10px]">{entry.destination_academic_year_name}</p>
                    </td>

                    <td className="px-4 py-3 text-muted-foreground">
                      {entry.previous_decision ? (
                        <div>
                          <span className="font-semibold text-foreground">{entry.previous_decision}</span>
                          {entry.previous_destination && (
                            <p className="text-[11px]">{entry.previous_destination}</p>
                          )}
                        </div>
                      ) : (
                        <span className="text-muted-foreground/70 italic">—</span>
                      )}
                    </td>

                    <td className="px-4 py-3">
                      <p className="text-foreground max-w-xs break-words">{entry.reason || '—'}</p>
                    </td>

                    <td className="px-4 py-3 text-muted-foreground whitespace-nowrap">
                      {entry.performed_by_name || 'System / School Admin'}
                    </td>
                  </tr>
                )
              })}

              {historyList.length === 0 && !isLoading && (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-muted-foreground">
                    No promotion history records found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination controls */}
        {totalPages > 1 && (
          <div className="px-5 py-3 border-t border-border flex items-center justify-between text-xs">
            <button
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              disabled={currentPage === 1}
              className="px-3 py-1 text-muted-foreground hover:bg-muted rounded-lg disabled:opacity-40 transition"
            >
              &larr; Previous
            </button>
            <span className="text-muted-foreground">
              Page {currentPage} of {totalPages}
            </span>
            <button
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              disabled={currentPage === totalPages}
              className="px-3 py-1 text-muted-foreground hover:bg-muted rounded-lg disabled:opacity-40 transition"
            >
              Next &rarr;
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
