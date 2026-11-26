import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import holidaysApi from '../api/holidaysApi'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'

import AppSelect from '@/components/ui/AppSelect'
export default function HolidayListTab({
  holidays = [],
  isLoading = false,
  academicYears = [],
  categories = [],
  filters,
  onFilterChange,
  onOpenCreateModal,
  onOpenCopyModal,
  onEditHoliday,
  isSchoolAdmin = true,
}) {
  const queryClient = useQueryClient()

  const [confirmDeleteHoliday, setConfirmDeleteHoliday] = useState(null)
  const [toggleWarning, setToggleWarning] = useState(null)
  const [alertMessage, setAlertMessage] = useState({ type: '', text: '' })

  // Toggle active mutation
  const toggleMutation = useMutation({
    mutationFn: (id) => holidaysApi.toggleHolidayActive(id),
    onSuccess: (updated) => {
      queryClient.invalidateQueries(['holidays'])
      queryClient.invalidateQueries(['holiday-calendar'])
      setToggleWarning(null)
      setAlertMessage({
        type: 'success',
        text: `Holiday "${updated.name}" is now ${updated.is_active ? 'Active' : 'Inactive'}.`,
      })
      setTimeout(() => setAlertMessage({ type: '', text: '' }), 4000)
    },
    onError: (err) => {
      const data = err.response?.data
      const msg = typeof data === 'object' ? Object.values(data).flat().join(' ') : err.message
      setAlertMessage({ type: 'danger', text: msg || 'Failed to toggle holiday status.' })
    },
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id) => holidaysApi.deleteHoliday(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['holidays'])
      queryClient.invalidateQueries(['holiday-calendar'])
      setConfirmDeleteHoliday(null)
      setAlertMessage({ type: 'success', text: 'Holiday deleted successfully.' })
      setTimeout(() => setAlertMessage({ type: '', text: '' }), 4000)
    },
    onError: (err) => {
      const data = err.response?.data
      const msg = typeof data === 'object' ? Object.values(data).flat().join(' ') : err.message
      setAlertMessage({ type: 'danger', text: msg || 'Failed to delete holiday.' })
      setConfirmDeleteHoliday(null)
    },
  })

  const handleToggleClick = async (holiday) => {
    // If holiday is currently active and has attendance records recorded, warn admin
    try {
      const conflicts = await holidaysApi.getAttendanceConflicts(holiday.id)
      if (conflicts.has_conflicts) {
        setToggleWarning({
          holiday,
          studentCount: conflicts.student_attendance_count,
          staffCount: conflicts.staff_attendance_count,
        })
        return
      }
    } catch (e) {
      // Ignore conflict fetch failure and proceed
    }
    toggleMutation.mutate(holiday.id)
  }

  // Summary counts
  const totalCount = holidays.length
  const activeCount = holidays.filter((h) => h.is_active).length
  const multiDayCount = holidays.filter((h) => h.start_date !== h.end_date).length

  return (
    <div className="space-y-6">
      {alertMessage.text && (
        <Alert variant={alertMessage.type} onClose={() => setAlertMessage({ type: '', text: '' })}>
          {alertMessage.text}
        </Alert>
      )}

      {/* Filter and Action Bar */}
      <div className="bg-background p-5 rounded-xl border border-border shadow-xs space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-foreground">Holiday Directory</h3>
            <p className="text-sm text-muted-foreground">
              Manage single-day and multi-day school holidays and observe working day integration.
            </p>
          </div>

          {isSchoolAdmin && (
            <div className="flex items-center gap-2.5">
              <Button variant="secondary" onClick={onOpenCopyModal} className="text-xs sm:text-sm">
                <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7v8a2 2 0 002 2h6M8 7V5a2 2 0 012-2h4.586a1 1 0 01.707.293l4.414 4.414a1 1 0 01.293.707V15a2 2 0 01-2 2h-2M8 7H6a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2v-2" />
                </svg>
                Copy from Previous Year
              </Button>

              <Button variant="primary" onClick={onOpenCreateModal} className="text-xs sm:text-sm">
                <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
                Add Holiday
              </Button>
            </div>
          )}
        </div>

        {/* Filters Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 pt-2 border-t border-border">
          {/* Search */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Search
            </label>
            <input
              type="text"
              placeholder="Search holiday name..."
              value={filters.search}
              onChange={(e) => onFilterChange('search', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 focus:ring-2 focus:ring-ring"
            />
          </div>

          {/* Academic Year */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Academic Year
            </label>
            <AppSelect
              value={filters.academicYear}
              onChange={(e) => onFilterChange('academicYear', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Academic Years</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Month Filter */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Month
            </label>
            <AppSelect
              value={filters.month || ''}
              onChange={(e) => onFilterChange('month', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Months</option>
              <option value="1">January</option>
              <option value="2">February</option>
              <option value="3">March</option>
              <option value="4">April</option>
              <option value="5">May</option>
              <option value="6">June</option>
              <option value="7">July</option>
              <option value="8">August</option>
              <option value="9">September</option>
              <option value="10">October</option>
              <option value="11">November</option>
              <option value="12">December</option>
            </AppSelect>
          </div>

          {/* Category */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Category
            </label>
            <AppSelect
              value={filters.category}
              onChange={(e) => onFilterChange('category', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Categories</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Status */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Status
            </label>
            <AppSelect
              value={filters.status}
              onChange={(e) => onFilterChange('status', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Statuses</option>
              <option value="active">Active Only</option>
              <option value="inactive">Inactive Only</option>
            </AppSelect>
          </div>

          {/* Reset Filters */}
          <div className="flex items-end">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                onFilterChange('search', '')
                onFilterChange('category', '')
                onFilterChange('status', '')
                onFilterChange('month', '')
                onFilterChange('startDate', '')
                onFilterChange('endDate', '')
              }}
              className="w-full text-xs py-2"
            >
              Clear Filters
            </Button>
          </div>
        </div>

        {/* Stats Badges */}
        <div className="flex items-center gap-3 pt-2 text-xs text-muted-foreground">
          <span>
            Total Holidays: <strong className="text-foreground">{totalCount}</strong>
          </span>
          <span>•</span>
          <span>
            Active: <strong className="text-primary">{activeCount}</strong>
          </span>
          <span>•</span>
          <span>
            Multi-Day: <strong className="text-primary">{multiDayCount}</strong>
          </span>
        </div>
      </div>

      {/* Holidays Table */}
      <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-16 text-center text-muted-foreground">
            <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2"></div>
            <p className="text-sm">Loading holidays...</p>
          </div>
        ) : holidays.length === 0 ? (
          <div className="py-16 text-center text-muted-foreground space-y-3">
            <svg className="w-12 h-12 mx-auto text-muted-foreground/70" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <p className="text-base font-medium text-foreground">No holidays found</p>
            <p className="text-xs text-muted-foreground max-w-sm mx-auto">
              There are no declared holidays matching your current filter criteria.
            </p>
            {isSchoolAdmin && (
              <div className="pt-2">
                <Button variant="primary" size="sm" onClick={onOpenCreateModal}>
                  + Declare New Holiday
                </Button>
              </div>
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider border-b border-border">
                <tr>
                  <th className="p-4">Holiday Name</th>
                  <th className="p-4">Category</th>
                  <th className="p-4">Academic Year</th>
                  <th className="p-4">Date / Duration</th>
                  <th className="p-4 text-center">Status</th>
                  {isSchoolAdmin && <th className="p-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {holidays.map((h) => {
                  const isSingle = h.start_date === h.end_date

                  return (
                    <tr key={h.id} className="hover:bg-muted/50 transition">
                      <td className="p-4">
                        <div className="font-semibold text-foreground">{h.name}</div>
                        {h.description && (
                          <div className="text-xs text-muted-foreground line-clamp-1 max-w-md">
                            {h.description}
                          </div>
                        )}
                      </td>
                      <td className="p-4">
                        <Badge variant="default">{h.category_name || 'Uncategorized'}</Badge>
                      </td>
                      <td className="p-4 text-xs font-medium text-foreground">
                        {h.academic_year_name}
                      </td>
                      <td className="p-4">
                        <div className="text-xs font-semibold text-foreground">
                          {isSingle ? (
                            h.start_date
                          ) : (
                            <span>
                              {h.start_date} <span className="text-muted-foreground">→</span> {h.end_date}
                            </span>
                          )}
                        </div>
                        <div className="text-[11px] text-muted-foreground">
                          {h.duration_days} day{h.duration_days > 1 ? 's' : ''}
                        </div>
                      </td>
                      <td className="p-4 text-center">
                        <Badge variant={h.is_active ? 'success' : 'default'}>
                          {h.is_active ? 'Active' : 'Inactive'}
                        </Badge>
                      </td>
                      {isSchoolAdmin && (
                        <td className="p-4 text-right">
                          <div className="inline-flex items-center gap-1.5">
                            <Button
                              variant="secondary"
                              size="sm"
                              onClick={() => onEditHoliday(h)}
                              className="text-xs"
                            >
                              Edit
                            </Button>
                            <Button
                              variant="secondary"
                              size="sm"
                              disabled={toggleMutation.isPending}
                              onClick={() => handleToggleClick(h)}
                              className={`text-xs ${
                                h.is_active
                                  ? 'text-amber-700 hover:bg-amber-50'
                                  : 'text-primary hover:bg-primary/10'
                              }`}
                            >
                              {h.is_active ? 'Deactivate' : 'Activate'}
                            </Button>
                            <Button
                              variant="secondary"
                              size="sm"
                              disabled={deleteMutation.isPending}
                              onClick={() => setConfirmDeleteHoliday(h)}
                              className="text-xs text-rose-600 hover:bg-rose-50"
                            >
                              Delete
                            </Button>
                          </div>
                        </td>
                      )}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Conflict Warning Modal for Toggle Active */}
      {toggleWarning && (
        <Modal
          isOpen={Boolean(toggleWarning)}
          onClose={() => setToggleWarning(null)}
          title="Attendance Records Exist on Holiday Dates"
        >
          <div className="space-y-4">
            <p className="text-sm text-muted-foreground">
              There are existing attendance records recorded on dates covered by{' '}
              <strong>{toggleWarning.holiday.name}</strong>:
            </p>
            <div className="p-3 bg-amber-50 rounded-lg text-xs text-amber-900 border border-amber-200 space-y-1">
              <div>
                • Student attendance records: <strong>{toggleWarning.studentCount}</strong>
              </div>
              <div>
                • Staff attendance records: <strong>{toggleWarning.staffCount}</strong>
              </div>
            </div>
            <p className="text-xs text-muted-foreground">
              Deactivating or reactivating this holiday will alter working-day validation and
              attendance percentage calculations. Existing attendance entries will remain preserved.
            </p>
            <div className="flex items-center justify-end gap-3 pt-3 border-t border-border">
              <Button variant="secondary" onClick={() => setToggleWarning(null)}>
                Cancel
              </Button>
              <Button
                variant="primary"
                onClick={() => toggleMutation.mutate(toggleWarning.holiday.id)}
              >
                Proceed & Change Status
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {/* Delete Confirmation Modal */}
      {confirmDeleteHoliday && (
        <Modal
          isOpen={Boolean(confirmDeleteHoliday)}
          onClose={() => setConfirmDeleteHoliday(null)}
          title="Confirm Delete Holiday"
        >
          <div className="space-y-4">
            <p className="text-sm text-muted-foreground">
              Are you sure you want to delete holiday{' '}
              <strong>"{confirmDeleteHoliday.name}"</strong>?
            </p>
            <p className="text-xs text-muted-foreground">
              This action cannot be undone. Dates covered by this holiday will revert to standard
              weekly working days.
            </p>
            <div className="flex items-center justify-end gap-3 pt-3 border-t border-border">
              <Button variant="secondary" onClick={() => setConfirmDeleteHoliday(null)}>
                Cancel
              </Button>
              <Button
                variant="danger"
                disabled={deleteMutation.isPending}
                onClick={() => deleteMutation.mutate(confirmDeleteHoliday.id)}
              >
                {deleteMutation.isPending ? 'Deleting...' : 'Delete Holiday'}
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}

