import React from 'react'

const MODULE_OPTIONS = [
  { value: '', label: 'All Modules' },
  { value: 'AUTH', label: 'Authentication & Security' },
  { value: 'STUDENTS', label: 'Students' },
  { value: 'PARENTS', label: 'Parents & Guardians' },
  { value: 'ACADEMICS', label: 'Academics' },
  { value: 'STAFF', label: 'Staff Management' },
  { value: 'ATTENDANCE', label: 'Attendance' },
  { value: 'HOLIDAYS', label: 'Holidays' },
  { value: 'LEAVES', label: 'Leaves' },
  { value: 'TIMETABLES', label: 'Timetables' },
  { value: 'SETTINGS', label: 'School Settings' },
]

const ACTION_OPTIONS = [
  { value: '', label: 'All Actions' },
  { value: 'CREATE', label: 'Create' },
  { value: 'UPDATE', label: 'Update' },
  { value: 'DELETE', label: 'Delete' },
  { value: 'VIEW', label: 'View' },
  { value: 'EXPORT', label: 'Export' },
  { value: 'LOGIN', label: 'Login' },
  { value: 'LOGOUT', label: 'Logout' },
  { value: 'LOGIN_FAILED', label: 'Login Failed' },
  { value: 'APPROVE', label: 'Approve' },
  { value: 'REJECT', label: 'Reject' },
  { value: 'CANCEL', label: 'Cancel' },
  { value: 'ASSIGN', label: 'Assign' },
  { value: 'BULK_ACTION', label: 'Bulk Action' },
]

export function ActivityLogFilters({ filters, onFilterChange, onResetFilters }) {
  const handleChange = (field, value) => {
    onFilterChange({ ...filters, [field]: value, page: 1 })
  }

  const hasActiveFilters = Boolean(
    filters.search ||
    filters.module ||
    filters.action ||
    filters.date_from ||
    filters.date_to
  )

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs mb-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {/* Search */}
        <div className="lg:col-span-2">
          <label className="block text-xs font-semibold text-slate-600 mb-1">
            Search Description or Entity
          </label>
          <div className="relative">
            <span className="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-slate-400">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </span>
            <input
              type="text"
              value={filters.search || ''}
              onChange={(e) => handleChange('search', e.target.value)}
              placeholder="Search actions, entities, notes..."
              className="w-full pl-9 pr-3 py-2 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
            />
          </div>
        </div>

        {/* Module Filter */}
        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">
            Module
          </label>
          <select
            value={filters.module || ''}
            onChange={(e) => handleChange('module', e.target.value)}
            className="w-full px-3 py-2 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
          >
            {MODULE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        {/* Action Filter */}
        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">
            Action
          </label>
          <select
            value={filters.action || ''}
            onChange={(e) => handleChange('action', e.target.value)}
            className="w-full px-3 py-2 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
          >
            {ACTION_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        {/* Reset Filter Button */}
        <div className="flex items-end">
          <button
            type="button"
            onClick={onResetFilters}
            disabled={!hasActiveFilters}
            className={`w-full py-2 px-3 text-sm font-medium rounded-lg border transition flex items-center justify-center gap-1.5 ${
              hasActiveFilters
                ? 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50 cursor-pointer shadow-xs'
                : 'border-slate-200 bg-slate-50 text-slate-400 cursor-not-allowed'
            }`}
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Clear Filters
          </button>
        </div>
      </div>

      {/* Date Range Sub-row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-4 pt-3 border-t border-slate-100">
        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">
            From Date
          </label>
          <input
            type="date"
            value={filters.date_from || ''}
            onChange={(e) => handleChange('date_from', e.target.value)}
            className="w-full px-3 py-1.5 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">
            To Date
          </label>
          <input
            type="date"
            value={filters.date_to || ''}
            onChange={(e) => handleChange('date_to', e.target.value)}
            className="w-full px-3 py-1.5 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
          />
        </div>
      </div>
    </div>
  )
}

export default ActivityLogFilters
