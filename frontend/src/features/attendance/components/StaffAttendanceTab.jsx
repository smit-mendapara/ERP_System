import { useState, useMemo, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import attendanceApi from '../api/attendanceApi'
import staffApi from '../../staff/api/staffApi'
import Button from '@/components/ui/AppButton'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'

import AppSelect from '@/components/ui/AppSelect'
export default function StaffAttendanceTab() {
  const queryClient = useQueryClient()
  const todayStr = useMemo(() => new Date().toISOString().split('T')[0], [])

  const [selectedDate, setSelectedDate] = useState(todayStr)
  const [selectedDepartmentId, setSelectedDepartmentId] = useState('')

  // Roster state
  const [roster, setRoster] = useState([])
  const [isOverride, setIsOverride] = useState(false)
  const [overrideReason, setOverrideReason] = useState('')
  const [confirmModalOpen, setConfirmModalOpen] = useState(false)
  const [message, setMessage] = useState({ type: '', text: '' })

  // 1. Fetch Departments
  const { data: departmentsResponse } = useQuery({
    queryKey: ['staff-departments'],
    queryFn: () => staffApi.getDepartments(),
  })
  const departments = departmentsResponse?.results || departmentsResponse || []

  // 2. Fetch Staff Attendance Sheet for Date
  const {
    data: sheetData,
    isLoading: isSheetLoading,
  } = useQuery({
    queryKey: ['staff-attendance-sheet', selectedDate, selectedDepartmentId],
    queryFn: () =>
      attendanceApi.getStaffSheet({
        date: selectedDate,
        department: selectedDepartmentId,
      }),
    enabled: !!selectedDate,
  })

  // Sync roster when sheet data loads
  useEffect(() => {
    if (sheetData?.staff) {
      setRoster(
        sheetData.staff.map((m) => ({
          staff: m.staff_id,
          employee_id: m.employee_id,
          full_name: m.full_name,
          department_name: m.department_name,
          designation_name: m.designation_name,
          category_name: m.category_name,
          status: m.status || 'PRESENT',
          remarks: m.remarks || '',
          original_status: m.is_recorded ? m.status : null,
        }))
      )
      setIsOverride(false)
      setOverrideReason('')
    } else {
      setRoster([])
    }
  }, [sheetData])

  // Mark all present
  const handleMarkAllPresent = () => {
    setRoster((prev) => prev.map((s) => ({ ...s, status: 'PRESENT' })))
  }

  // Change individual status
  const handleStatusChange = (staffId, newStatus) => {
    setRoster((prev) =>
      prev.map((s) => (s.staff === staffId ? { ...s, status: newStatus } : s))
    )
  }

  // Change remarks
  const handleRemarksChange = (staffId, text) => {
    setRoster((prev) =>
      prev.map((s) => (s.staff === staffId ? { ...s, remarks: text } : s))
    )
  }

  // Save mutation
  const saveMutation = useMutation({
    mutationFn: (payload) => attendanceApi.saveStaffBulk(payload),
    onSuccess: (data) => {
      setMessage({
        type: 'success',
        text: `Staff attendance saved: ${data.present_count} Present, ${data.absent_count} Absent, ${data.half_day_count} Half Day, ${data.on_leave_count} On Leave.`,
      })
      setConfirmModalOpen(false)
      queryClient.invalidateQueries(['staff-attendance-sheet'])
      queryClient.invalidateQueries(['staff-attendance-summary'])
      setTimeout(() => setMessage({ type: '', text: '' }), 5000)
    },
    onError: (err) => {
      const errData = err.response?.data
      let text = 'Failed to save staff attendance.'
      if (errData?.non_working_day) {
        text = errData.detail || 'Selected date is a non-working day. Check the override box to proceed.'
      } else if (typeof errData === 'object') {
        text = Object.values(errData).flat().join(' ')
      } else if (err.message) {
        text = err.message
      }
      setMessage({ type: 'danger', text })
      setConfirmModalOpen(false)
    },
  })

  const handleSubmitAttempt = (e) => {
    e.preventDefault()
    if (!sheetData?.is_working_day && !isOverride) {
      const reasonType = sheetData?.is_holiday
        ? `Declared holiday (${sheetData.holiday_name})`
        : `${sheetData?.weekday_name || 'Selected date'} is configured as a non-working day`
      setMessage({
        type: 'danger',
        text: `${reasonType}. Enable the exception override with a justification reason to record attendance.`,
      })
      return
    }

    if (isOverride && !overrideReason.trim()) {
      setMessage({
        type: 'danger',
        text: 'Please provide an override reason for recording attendance on a non-working day or holiday.',
      })
      return
    }

    if (sheetData?.session_status === 'SUBMITTED') {
      setConfirmModalOpen(true)
    } else {
      executeSave()
    }
  }

  const executeSave = () => {
    const payload = {
      date: selectedDate,
      is_override: isOverride,
      override_reason: overrideReason.trim(),
      records: roster.map((s) => ({
        staff: s.staff,
        status: s.status,
        remarks: s.remarks,
      })),
    }
    saveMutation.mutate(payload)
  }

  const presentCount = roster.filter((r) => r.status === 'PRESENT').length
  const absentCount = roster.filter((r) => r.status === 'ABSENT').length
  const halfDayCount = roster.filter((r) => r.status === 'HALF_DAY').length
  const onLeaveCount = roster.filter((r) => r.status === 'ON_LEAVE').length

  return (
    <div className="space-y-6">
      {/* Messages */}
      {message.text && (
        <Alert variant={message.type} onClose={() => setMessage({ type: '', text: '' })}>
          {message.text}
        </Alert>
      )}

      {/* Controls */}
      <div className="bg-background p-5 rounded-xl border border-border shadow-xs">
        <h3 className="text-base font-semibold text-foreground mb-4">Select Staff Attendance Date</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {/* Date */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Attendance Date
            </label>
            <input
              type="date"
              max={todayStr}
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            />
          </div>

          {/* Department Filter */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Department (Optional Filter)
            </label>
            <AppSelect
              value={selectedDepartmentId}
              onChange={(e) => setSelectedDepartmentId(e.target.value)}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            >
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </AppSelect>
          </div>
        </div>

        {/* Non-working day & Holiday banner */}
        {sheetData?.is_holiday ? (
          <div className="mt-4 p-3 bg-purple-50 border border-purple-200 rounded-lg text-sm text-purple-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <svg className="w-5 h-5 text-purple-600 shrink-0" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M6 2a1 1 0 00-1 1v1H4a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V6a2 2 0 00-2-2h-1V3a1 1 0 10-2 0v1H7V3a1 1 0 00-1-1zm0 5a1 1 0 000 2h8a1 1 0 100-2H6z" clipRule="evenodd" />
              </svg>
              <span>
                <strong>Declared Holiday:</strong> {sheetData.holiday_name} ({sheetData.date}).
              </span>
            </div>
            <label className="flex items-center gap-2 cursor-pointer font-medium text-purple-900 shrink-0">
              <input
                type="checkbox"
                checked={isOverride}
                onChange={(e) => setIsOverride(e.target.checked)}
                className="w-4 h-4 rounded text-purple-600 focus:ring-purple-500"
              />
              Enable Holiday Override
            </label>
          </div>
        ) : sheetData && !sheetData.is_working_day ? (
          <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg text-sm text-amber-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <svg className="w-5 h-5 text-amber-600 shrink-0" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
              <span>
                <strong>Non-Working Day:</strong> {sheetData.weekday_name} is configured as a non-working day.
              </span>
            </div>
            <label className="flex items-center gap-2 cursor-pointer font-medium text-amber-900 shrink-0">
              <input
                type="checkbox"
                checked={isOverride}
                onChange={(e) => setIsOverride(e.target.checked)}
                className="w-4 h-4 rounded text-primary"
              />
              Enable Non-Working Day Override
            </label>
          </div>
        ) : null}

        {isOverride && (
          <div className="mt-3">
            <label className="block text-xs font-semibold text-amber-900 uppercase tracking-wider mb-1">
              Override Justification Reason *
            </label>
            <input
              type="text"
              value={overrideReason}
              onChange={(e) => setOverrideReason(e.target.value)}
              placeholder="e.g., Special staff training, sports meet, administrative session..."
              className="w-full text-sm rounded-lg border border-amber-300 p-2.5 bg-amber-50/50 text-foreground"
              required
            />
          </div>
        )}
      </div>

      {/* Roster Area */}
      {isSheetLoading ? (
        <div className="bg-background p-12 rounded-xl border border-border text-center text-muted-foreground">
          <p className="text-sm">Loading staff roster...</p>
        </div>
      ) : roster.length === 0 ? (
        <div className="bg-background p-12 rounded-xl border border-border text-center text-muted-foreground">
          <p className="text-base font-medium">No active staff members found.</p>
        </div>
      ) : (
        <form onSubmit={handleSubmitAttempt} className="space-y-4">
          {/* Header Bar */}
          <div className="bg-background p-4 rounded-xl border border-border shadow-xs flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <span
                className={`px-3 py-1 rounded-full text-xs font-semibold uppercase tracking-wider inline-flex items-center gap-1.5 ${
                  sheetData?.session_status === 'SUBMITTED'
                    ? 'bg-primary/10 text-primary border border-primary/30'
                    : 'bg-amber-50 text-amber-700 border border-amber-200'
                }`}
              >
                <span
                  className={`w-2 h-2 rounded-full ${
                    sheetData?.session_status === 'SUBMITTED' ? 'bg-emerald-500' : 'bg-amber-500'
                  }`}
                />
                {sheetData?.session_status === 'SUBMITTED' ? 'Submitted' : 'Not Marked'}
              </span>

              <div className="text-xs sm:text-sm text-muted-foreground flex flex-wrap gap-2">
                <span>Active: <strong className="text-foreground">{roster.length}</strong></span>
                <span>• Present: <strong className="text-primary">{presentCount}</strong></span>
                <span>• Absent: <strong className="text-rose-700">{absentCount}</strong></span>
                <span>• Half Day: <strong className="text-amber-700">{halfDayCount}</strong></span>
                <span>• On Leave: <strong className="text-blue-700">{onLeaveCount}</strong></span>
              </div>
            </div>

            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={handleMarkAllPresent}
            >
              Mark All Present
            </Button>
          </div>

          {/* Table */}
          <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-foreground">
                <thead className="bg-muted/50 border-b border-border text-xs uppercase tracking-wider text-muted-foreground">
                  <tr>
                    <th className="py-3 px-4 w-32">Emp ID</th>
                    <th className="py-3 px-4">Staff Member</th>
                    <th className="py-3 px-4">Department / Designation</th>
                    <th className="py-3 px-4 w-96">Attendance Status</th>
                    <th className="py-3 px-4">Remarks / Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {roster.map((m) => (
                    <tr
                      key={m.staff}
                      className={
                        m.status === 'ABSENT'
                          ? 'bg-rose-50/30'
                          : m.status === 'ON_LEAVE'
                          ? 'bg-blue-50/20'
                          : m.status === 'HALF_DAY'
                          ? 'bg-amber-50/20'
                          : 'hover:bg-muted/50'
                      }
                    >
                      <td className="py-3.5 px-4 font-mono text-xs text-muted-foreground">
                        {m.employee_id}
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="font-medium text-foreground">{m.full_name}</span>
                        <span className="block text-xs text-muted-foreground">{m.category_name}</span>
                      </td>
                      <td className="py-3.5 px-4 text-xs text-muted-foreground">
                        <div>{m.department_name || '—'}</div>
                        <div className="text-muted-foreground">{m.designation_name || ''}</div>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="inline-flex rounded-lg border border-border p-0.5 bg-muted">
                          <button
                            type="button"
                            onClick={() => handleStatusChange(m.staff, 'PRESENT')}
                            className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer ${
                              m.status === 'PRESENT'
                                ? 'bg-primary text-white shadow-xs'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            Present
                          </button>
                          <button
                            type="button"
                            onClick={() => handleStatusChange(m.staff, 'ABSENT')}
                            className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer ${
                              m.status === 'ABSENT'
                                ? 'bg-rose-600 text-white shadow-xs'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            Absent
                          </button>
                          <button
                            type="button"
                            onClick={() => handleStatusChange(m.staff, 'HALF_DAY')}
                            className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer ${
                              m.status === 'HALF_DAY'
                                ? 'bg-amber-500 text-white shadow-xs'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            Half Day
                          </button>
                          <button
                            type="button"
                            onClick={() => handleStatusChange(m.staff, 'ON_LEAVE')}
                            className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer ${
                              m.status === 'ON_LEAVE'
                                ? 'bg-blue-600 text-white shadow-xs'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            On Leave
                          </button>
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <input
                          type="text"
                          value={m.remarks}
                          onChange={(e) => handleRemarksChange(m.staff, e.target.value)}
                          placeholder="Optional remarks..."
                          className="w-full text-xs rounded-md border border-border p-1.5 bg-background text-foreground placeholder-slate-400 focus:ring-1 focus:ring-ring focus:outline-hidden"
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="p-4 bg-muted/50 border-t border-border flex items-center justify-between">
              <span className="text-xs text-muted-foreground">
                {sheetData?.session_status === 'SUBMITTED'
                  ? 'Previously submitted. Saving will log audit corrections for modified statuses.'
                  : 'Attendance has not been submitted yet.'}
              </span>
              <Button type="submit" disabled={saveMutation.isPending}>
                {saveMutation.isPending ? 'Saving...' : 'Submit Staff Attendance'}
              </Button>
            </div>
          </div>
        </form>
      )}

      {/* Confirmation Modal */}
      <Modal
        isOpen={confirmModalOpen}
        onClose={() => setConfirmModalOpen(false)}
        title="Confirm Staff Attendance Update"
      >
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Staff attendance for <strong>{selectedDate}</strong> was already submitted.
          </p>
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
            <strong>Audit Notice:</strong> Saving changes will log an audit correction for every staff member whose status is altered.
          </div>
          <div className="flex justify-end gap-3 pt-3 border-t border-border">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setConfirmModalOpen(false)}
            >
              Cancel
            </Button>
            <Button
              type="button"
              onClick={executeSave}
              disabled={saveMutation.isPending}
            >
              {saveMutation.isPending ? 'Updating...' : 'Yes, Update Attendance'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

