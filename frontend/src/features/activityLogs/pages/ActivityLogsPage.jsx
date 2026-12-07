import React, { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/features/auth/context/AuthContext'
import { activityLogsApi } from '../api/activityLogsApi'
import showToast from '@/utils/toast'
import ActivityLogFilters from '../components/ActivityLogFilters'
import ActivityLogTable from '../components/ActivityLogTable'
import ActivityLogDetailModal from '../components/ActivityLogDetailModal'

export function ActivityLogsPage() {
  const navigate = useNavigate()
  const { logout } = useAuth()
  const [filters, setFilters] = useState({
    search: '',
    module: '',
    action: '',
    date_from: '',
    date_to: '',
    page: 1,
  })

  const [logs, setLogs] = useState([])
  const [totalCount, setTotalCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)
  const [error, setError] = useState(null)

  const [selectedLog, setSelectedLog] = useState(null)
  const [isDetailOpen, setIsDetailOpen] = useState(false)

  // Fetch logs whenever filters change
  const fetchLogs = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = {
        page: filters.page,
        page_size: 25,
      }
      if (filters.search?.trim()) params.search = filters.search.trim()
      if (filters.module) params.module = filters.module
      if (filters.action) params.action = filters.action
      if (filters.date_from) params.date_from = filters.date_from
      if (filters.date_to) params.date_to = filters.date_to

      const data = await activityLogsApi.getActivityLogs(params)
      setLogs(data.results || [])
      setTotalCount(data.count || 0)
    } catch (err) {
      console.error('Failed to load activity logs:', err)
      if (err.response?.status === 403) {
        setError('Access denied: Activity Logs are restricted exclusively to School Administrators.')
      } else {
        setError('Failed to load activity logs. Please check your network connection and try again.')
      }
      setLogs([])
      setTotalCount(0)
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    // Debounce search input if search changed, otherwise load immediately
    const timer = setTimeout(() => {
      fetchLogs()
    }, 250)

    return () => clearTimeout(timer)
  }, [fetchLogs])

  const handleFilterChange = (newFilters) => {
    setFilters(newFilters)
  }

  const handleResetFilters = () => {
    setFilters({
      search: '',
      module: '',
      action: '',
      date_from: '',
      date_to: '',
      page: 1,
    })
  }

  const handlePageChange = (newPage) => {
    setFilters((prev) => ({ ...prev, page: newPage }))
  }

  const handleSelectLog = async (logItem) => {
    setSelectedLog(logItem)
    setIsDetailOpen(true)

    // Load full detail including changes and metadata if not fully populated
    try {
      const fullLog = await activityLogsApi.getActivityLogById(logItem.id)
      setSelectedLog(fullLog)
    } catch (err) {
      console.error('Failed to load log details:', err)
      showToast.error('Failed to load log details.')
    }
  }

  const handleExportCsv = async () => {
    setExporting(true)
    try {
      const exportParams = {}
      if (filters.search?.trim()) exportParams.search = filters.search.trim()
      if (filters.module) exportParams.module = filters.module
      if (filters.action) exportParams.action = filters.action
      if (filters.date_from) exportParams.date_from = filters.date_from
      if (filters.date_to) exportParams.date_to = filters.date_to

      await activityLogsApi.exportActivityLogsCsv(exportParams)
      showToast.success('Activity logs exported successfully.')
    } catch (err) {
      console.error('Failed to export activity logs CSV:', err)
      showToast.error('Failed to export activity logs CSV. Please try again.')
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Activity Logs
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Centralized, immutable audit trail of system events, administrative changes, and user activities.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={handleExportCsv}
            disabled={exporting || loading}
            className={`inline-flex items-center px-4 py-2 border rounded-lg text-sm font-medium transition shadow-2xs ${
              exporting || loading
                ? 'border-border bg-muted text-muted-foreground cursor-not-allowed'
                : 'border-border bg-background text-foreground hover:bg-muted/50 cursor-pointer'
            }`}
          >
            {exporting ? (
              <>
                <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin mr-2"></div>
                Exporting...
              </>
            ) : (
              <>
                <svg className="w-4 h-4 mr-2 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
                Export CSV
              </>
            )}
          </button>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <svg className="w-5 h-5 text-rose-600 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <span>{error}</span>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={fetchLogs}
              className="text-xs font-semibold text-rose-900 underline hover:no-underline cursor-pointer"
            >
              Retry
            </button>
            <button
              type="button"
              onClick={async () => {
                await logout()
                navigate('/login', { replace: true })
              }}
              className="text-xs font-semibold text-rose-800 border border-rose-300 bg-white px-2.5 py-1 rounded-md hover:bg-rose-50 cursor-pointer shadow-2xs"
            >
              Sign out
            </button>
          </div>
        </div>
      )}

      {/* Filters Component */}
      <ActivityLogFilters
        filters={filters}
        onFilterChange={handleFilterChange}
        onResetFilters={handleResetFilters}
      />

      {/* Table Component */}
      <ActivityLogTable
        logs={logs}
        loading={loading}
        totalCount={totalCount}
        currentPage={filters.page}
        pageSize={25}
        onPageChange={handlePageChange}
        onSelectLog={handleSelectLog}
      />

      {/* Detail Modal Component */}
      <ActivityLogDetailModal
        log={selectedLog}
        isOpen={isDetailOpen}
        onClose={() => {
          setIsDetailOpen(false)
          setSelectedLog(null)
        }}
      />
    </div>
  )
}

export default ActivityLogsPage
