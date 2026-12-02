import { useState, useMemo, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import attendanceApi from '../api/attendanceApi'
import { academicsApi } from '../../academics/api/academicsApi'
import Button from '@/components/ui/AppButton'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'

import AppSelect from '@/components/ui/AppSelect'
export default function StudentAttendanceTab() {
  const { isSchoolAdmin } = useAuth()
  const queryClient = useQueryClient()
  const todayStr = useMemo(() => new Date().toISOString().split('T')[0], [])

  const [selectedYearId, setSelectedYearId] = useState('')
  const [selectedDate, setSelectedDate] = useState(todayStr)
  const [selectedClassId, setSelectedClassId] = useState('')
  const [selectedSectionId, setSelectedSectionId] = useState('')

  // Roster state for edits
  const [roster, setRoster] = useState([])
  const [isOverride, setIsOverride] = useState(false)
  const [overrideReason, setOverrideReason] = useState('')
  const [confirmModalOpen, setConfirmModalOpen] = useState(false)
  const [message, setMessage] = useState({ type: '', text: '' })

  // 1. Fetch Academic Years
  const { data: academicYears = [] } = useQuery({
    queryKey: ['academic-years'],
    queryFn: () => academicsApi.getAcademicYears(),
  })

  // Set active year by default
  const activeYearId = useMemo(() => {
    if (selectedYearId) return selectedYearId
    const active = academicYears.find((y) => y.is_active) || academicYears[0]
    return active?.id || ''
  }, [academicYears, selectedYearId])

  // Fetch Class Teacher Assigned Sections (if non-admin)
  const { data: mySectionsData } = useQuery({
    queryKey: ['attendance-my-sections'],
    queryFn: () => attendanceApi.getMySections(),
  })

  const isTeacherRestricted = Boolean(mySectionsData && !mySectionsData.is_admin)
  const assignments = useMemo(() => mySectionsData?.assignments || [], [mySectionsData])

  // Automatically select assigned class and section if teacher-restricted
  useEffect(() => {
    if (isTeacherRestricted && assignments.length > 0) {
      const currentValid = assignments.some((a) => a.section_id === selectedSectionId)
      if (!currentValid) {
        const first = assignments[0]
        if (first.academic_year_id) setSelectedYearId(first.academic_year_id)
        setSelectedClassId(first.class_id)
        setSelectedSectionId(first.section_id)
      }
    }
  }, [isTeacherRestricted, assignments, selectedSectionId])

  // 2. Fetch Academic Classes
  const { data: academicClasses = [] } = useQuery({
    queryKey: ['academic-classes', activeYearId],
    queryFn: () => academicsApi.getAcademicClasses(activeYearId),
    enabled: !!activeYearId && !isTeacherRestricted,
  })

  // 3. Fetch Sections for Selected Class
  const { data: sections = [] } = useQuery({
    queryKey: ['sections', selectedClassId],
    queryFn: () => academicsApi.getSections(selectedClassId),
    enabled: !!selectedClassId && !isTeacherRestricted,
  })

  // 4. Fetch Attendance Sheet for Section & Date
  const {
    data: sheetData,
    isLoading: isSheetLoading,
    refetch: refetchSheet,
  } = useQuery({
    queryKey: ['student-attendance-sheet', activeYearId, selectedSectionId, selectedDate],
    queryFn: () =>
      attendanceApi.getStudentSheet({
        academic_year: activeYearId,
        section: selectedSectionId,
        date: selectedDate,
      }),
    enabled: !!activeYearId && !!selectedSectionId && !!selectedDate,
  })

  // Sync roster when sheet data loads
  useEffect(() => {
    if (sheetData?.students) {
      setRoster(
        sheetData.students.map((s) => ({
          student: s.student_id,
          admission_number: s.admission_number,
          full_name: s.full_name,
          roll_number: s.roll_number,
          status: s.status || 'PRESENT',
          remarks: s.remarks || '',
          original_status: s.is_recorded ? s.status : null,
        }))
      )
      setIsOverride(false)
      setOverrideReason('')
    } else {
      setRoster([])
    }
  }, [sheetData])

  // Mark all present / absent
  const handleMarkAll = (newStatus) => {
    setRoster((prev) => prev.map((s) => ({ ...s, status: newStatus })))
  }

  // Toggle individual status
  const handleStatusChange = (studentId, newStatus) => {
    setRoster((prev) =>
      prev.map((s) => (s.student === studentId ? { ...s, status: newStatus } : s))
    )
  }

  // Update remarks
  const handleRemarksChange = (studentId, text) => {
    setRoster((prev) =>
      prev.map((s) => (s.student === studentId ? { ...s, remarks: text } : s))
    )
  }

  // Save mutation
  const saveMutation = useMutation({
    mutationFn: (payload) => attendanceApi.saveStudentBulk(payload),
    onSuccess: (data) => {
      setMessage({
        type: 'success',
        text: `Attendance saved successfully: ${data.present_count} Present, ${data.absent_count} Absent.`,
      })
      setConfirmModalOpen(false)
      queryClient.invalidateQueries(['student-attendance-sheet'])
      queryClient.invalidateQueries(['student-attendance-summary'])
      setTimeout(() => setMessage({ type: '', text: '' }), 5000)
    },
    onError: (err) => {
      const errData = err.response?.data
      let text = 'Failed to save attendance.'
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

    if (sheetData?.is_holiday && !isSchoolAdmin) {
      setMessage({
        type: 'danger',
        text: `Attendance cannot be recorded on declared holiday "${sheetData.holiday_name}". Only School Administrators may authorize an attendance override on a school holiday.`,
      })
      return
    }

    if (!sheetData?.is_working_day && !isOverride) {
      const reasonType = sheetData?.is_holiday
        ? `Declared holiday (${sheetData.holiday_name})`
        : `${sheetData?.weekday_name || 'Selected date'} is configured as a non-working day`
      setMessage({
        type: 'danger',
        text: `${reasonType}. You must enable the exception override and specify a justification reason.`,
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

    // If already submitted, open confirmation modal
    if (sheetData?.session_status === 'SUBMITTED') {
      setConfirmModalOpen(true)
    } else {
      executeSave()
    }
  }

  const executeSave = () => {
    const payload = {
      academic_year: activeYearId,
      academic_class: selectedClassId,
      section: selectedSectionId,
      date: selectedDate,
      is_override: isOverride,
      override_reason: overrideReason.trim(),
      records: roster.map((s) => ({
        student: s.student,
        status: s.status,
        remarks: s.remarks,
      })),
    }
    saveMutation.mutate(payload)
  }

  const presentCount = roster.filter((r) => r.status === 'PRESENT').length
  const absentCount = roster.filter((r) => r.status === 'ABSENT').length

  return (
    <div className="space-y-6">
      {/* Alert Messages */}
      {message.text && (
        <Alert variant={message.type} onClose={() => setMessage({ type: '', text: '' })}>
          {message.text}
        </Alert>
      )}

      {/* Control Panel: Filters */}
      <div className="bg-background p-5 rounded-xl border border-border shadow-xs">
        <h3 className="text-base font-semibold text-foreground mb-4">Select Attendance Context</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Academic Year */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Academic Year
            </label>
            <AppSelect
              value={activeYearId}
              onChange={(e) => {
                setSelectedYearId(e.target.value)
                setSelectedClassId('')
                setSelectedSectionId('')
              }}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            >
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>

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

          {/* Academic Class & Section */}
          {isTeacherRestricted ? (
            <div className="col-span-1 sm:col-span-2">
              <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                My Class & Section
              </label>
              {assignments.length === 1 ? (
                <div className="flex items-center gap-2 px-3 py-2.5 rounded-lg border border-border bg-muted/40 text-foreground font-medium text-sm">
                  <span className="w-2 h-2 rounded-full bg-emerald-500 shrink-0"></span>
                  <span>{assignments[0].display_name}</span>
                  <span className="text-xs text-muted-foreground ml-auto">(Assigned Class Teacher)</span>
                </div>
              ) : assignments.length > 1 ? (
                <AppSelect
                  value={selectedSectionId}
                  onChange={(e) => {
                    const found = assignments.find((a) => a.section_id === e.target.value)
                    if (found) {
                      if (found.academic_year_id) setSelectedYearId(found.academic_year_id)
                      setSelectedClassId(found.class_id)
                      setSelectedSectionId(found.section_id)
                    }
                  }}
                  className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
                >
                  {assignments.map((a) => (
                    <option key={a.section_id} value={a.section_id}>
                      {a.display_name}
                    </option>
                  ))}
                </AppSelect>
              ) : (
                <div className="px-3 py-2.5 rounded-lg border border-amber-200 bg-amber-50 dark:bg-amber-950/30 text-amber-800 dark:text-amber-300 text-sm">
                  No class assigned as Class Teacher
                </div>
              )}
            </div>
          ) : (
            <>
              {/* Academic Class */}
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                  Class
                </label>
                <AppSelect
                  value={selectedClassId}
                  onChange={(e) => {
                    setSelectedClassId(e.target.value)
                    setSelectedSectionId('')
                  }}
                  className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
                  disabled={!activeYearId}
                >
                  <option value="">— Select Class —</option>
                  {academicClasses.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.class_grade_name || c.class_grade?.name || 'Class'}
                    </option>
                  ))}
                </AppSelect>
              </div>

              {/* Section */}
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                  Section
                </label>
                <AppSelect
                  value={selectedSectionId}
                  onChange={(e) => setSelectedSectionId(e.target.value)}
                  className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
                  disabled={!selectedClassId}
                >
                  <option value="">
                    {!selectedClassId
                      ? '— Select Class First —'
                      : sections.length === 0
                      ? 'No sections found'
                      : '— Select Section —'}
                  </option>
                  {sections.map((s) => (
                    <option key={s.id} value={s.id}>
                      Section {s.name}
                    </option>
                  ))}
                </AppSelect>
              </div>
            </>
          )}
        </div>

        {/* Non-working day & Holiday notification */}
        {sheetData?.is_holiday ? (
          <div className="mt-4 p-3 bg-purple-50 border border-purple-200 rounded-lg text-sm text-purple-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <svg className="w-5 h-5 text-purple-600 shrink-0" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M6 2a1 1 0 00-1 1v1H4a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V6a2 2 0 00-2-2h-1V3a1 1 0 10-2 0v1H7V3a1 1 0 00-1-1zm0 5a1 1 0 000 2h8a1 1 0 100-2H6z" clipRule="evenodd" />
              </svg>
              <span>
                <strong>Declared Holiday:</strong> {sheetData.holiday_name} ({sheetData.date}).
                {!isSchoolAdmin && ' Attendance is blocked on school holidays. Only School Administrators can authorize an override.'}
              </span>
            </div>
            {isSchoolAdmin && (
              <label className="flex items-center gap-2 cursor-pointer font-medium text-purple-900 shrink-0">
                <input
                  type="checkbox"
                  checked={isOverride}
                  onChange={(e) => setIsOverride(e.target.checked)}
                  className="w-4 h-4 rounded text-purple-600 focus:ring-purple-500"
                />
                Enable Holiday Override (Admin)
              </label>
            )}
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
              placeholder="e.g., Weekend remedial class, sports meet, or special authorized session..."
              className="w-full text-sm rounded-lg border border-amber-300 p-2.5 bg-amber-50/50 text-foreground"
              required
            />
          </div>
        )}
      </div>

      {/* Roster Area */}
      {!selectedSectionId ? (
        <div className="bg-background p-12 rounded-xl border border-border text-center text-muted-foreground">
          <svg className="w-12 h-12 mx-auto text-muted-foreground/70 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
          </svg>
          <p className="text-base font-medium">Please select an Academic Class and Section to load the attendance sheet.</p>
        </div>
      ) : isSheetLoading ? (
        <div className="bg-background p-12 rounded-xl border border-border text-center text-muted-foreground">
          <p className="text-sm">Loading attendance roster...</p>
        </div>
      ) : roster.length === 0 ? (
        <div className="bg-background p-12 rounded-xl border border-border text-center text-muted-foreground">
          <p className="text-base font-medium">No students are actively enrolled in Section {sheetData?.section_name} for this academic year.</p>
        </div>
      ) : (
        <form onSubmit={handleSubmitAttempt} className="space-y-4">
          {/* Header Bar with Status and Quick Actions */}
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

              <div className="text-sm text-muted-foreground">
                Total Enrolled: <strong className="text-foreground">{roster.length}</strong> |
                Present: <strong className="text-primary">{presentCount}</strong> |
                Absent: <strong className="text-rose-700">{absentCount}</strong>
              </div>
            </div>

            {/* Quick Actions */}
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => handleMarkAll('PRESENT')}
              >
                Mark All Present
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => handleMarkAll('ABSENT')}
              >
                Mark All Absent
              </Button>
            </div>
          </div>

          {/* Roster Table */}
          <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-foreground">
                <thead className="bg-muted/50 border-b border-border text-xs uppercase tracking-wider text-muted-foreground">
                  <tr>
                    <th className="py-3 px-4 w-16">Roll</th>
                    <th className="py-3 px-4 w-32">Adm No</th>
                    <th className="py-3 px-4">Student Name</th>
                    <th className="py-3 px-4 w-60">Status</th>
                    <th className="py-3 px-4">Remarks / Absence Reason</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {roster.map((s, idx) => (
                    <tr
                      key={s.student}
                      className={s.status === 'ABSENT' ? 'bg-rose-50/30' : 'hover:bg-muted/50'}
                    >
                      <td className="py-3.5 px-4 font-mono text-muted-foreground">
                        {s.roll_number || `#${idx + 1}`}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-xs text-muted-foreground">
                        {s.admission_number}
                      </td>
                      <td className="py-3.5 px-4 font-medium text-foreground">
                        {s.full_name}
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="inline-flex rounded-lg border border-border p-0.5 bg-muted">
                          <button
                            type="button"
                            onClick={() => handleStatusChange(s.student, 'PRESENT')}
                            className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer ${
                              s.status === 'PRESENT'
                                ? 'bg-primary text-white shadow-xs'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            Present
                          </button>
                          <button
                            type="button"
                            onClick={() => handleStatusChange(s.student, 'ABSENT')}
                            className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer ${
                              s.status === 'ABSENT'
                                ? 'bg-rose-600 text-white shadow-xs'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            Absent
                          </button>
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <input
                          type="text"
                          value={s.remarks}
                          onChange={(e) => handleRemarksChange(s.student, e.target.value)}
                          placeholder={s.status === 'ABSENT' ? 'Reason for absence...' : 'Optional notes...'}
                          className="w-full text-xs rounded-md border border-border p-1.5 bg-background text-foreground placeholder-slate-400 focus:ring-1 focus:ring-ring focus:outline-hidden"
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Bottom Actions */}
            <div className="p-4 bg-muted/50 border-t border-border flex items-center justify-between">
              <span className="text-xs text-muted-foreground">
                {sheetData?.session_status === 'SUBMITTED'
                  ? 'Previously submitted. Edits will log an audit correction.'
                  : 'Attendance has not been submitted yet.'}
              </span>
              <Button
                type="submit"
                disabled={saveMutation.isPending || (sheetData?.is_holiday && !isSchoolAdmin)}
              >
                {saveMutation.isPending ? 'Saving...' : 'Submit Attendance'}
              </Button>
            </div>
          </div>
        </form>
      )}

      {/* Overwrite Confirmation Modal */}
      <Modal
        isOpen={confirmModalOpen}
        onClose={() => setConfirmModalOpen(false)}
        title="Confirm Attendance Update"
      >
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Attendance for <strong>Section {sheetData?.section_name}</strong> on <strong>{selectedDate}</strong> was already submitted.
          </p>
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
            <strong>Audit Notice:</strong> Saving changes will log an official correction record for every student whose status was modified.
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

