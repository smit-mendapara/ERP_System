import { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import attendanceApi from '../api/attendanceApi'
import { academicsApi } from '../../academics/api/academicsApi'
import Button from '@/components/ui/AppButton'
import showToast from '@/utils/toast'

import AppSelect from '@/components/ui/AppSelect'
export default function StudentReportsTab() {
  const todayStr = useMemo(() => new Date().toISOString().split('T')[0], [])
  const monthAgoStr = useMemo(() => {
    const d = new Date()
    d.setDate(d.getDate() - 30)
    return d.toISOString().split('T')[0]
  }, [])

  const [selectedYearId, setSelectedYearId] = useState('')
  const [selectedClassId, setSelectedClassId] = useState('')
  const [selectedSectionId, setSelectedSectionId] = useState('')
  const [startDate, setStartDate] = useState(monthAgoStr)
  const [endDate, setEndDate] = useState(todayStr)
  const [searchTerm, setSearchTerm] = useState('')
  const [activeSubTab, setActiveSubTab] = useState('students') // 'students' or 'daily'

  // 1. Fetch Academic Years
  const { data: academicYears = [] } = useQuery({
    queryKey: ['academic-years'],
    queryFn: () => academicsApi.getAcademicYears(),
  })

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
  useState(() => {
    // will be synced via useEffect
  })
  useMemo(() => {
    if (isTeacherRestricted && assignments.length > 0) {
      const currentValid = assignments.some((a) => a.section_id === selectedSectionId)
      if (!currentValid) {
        const first = assignments[0]
        if (first.academic_year_id && !selectedYearId) setSelectedYearId(first.academic_year_id)
        if (!selectedClassId) setSelectedClassId(first.class_id)
        if (!selectedSectionId) setSelectedSectionId(first.section_id)
      }
    }
  }, [isTeacherRestricted, assignments, selectedSectionId, selectedClassId, selectedYearId])

  // 2. Fetch Classes
  const { data: academicClasses = [] } = useQuery({
    queryKey: ['academic-classes', activeYearId],
    queryFn: () => academicsApi.getAcademicClasses(activeYearId),
    enabled: !!activeYearId && !isTeacherRestricted,
  })

  // 3. Fetch Sections
  const { data: sections = [] } = useQuery({
    queryKey: ['sections', selectedClassId],
    queryFn: () => academicsApi.getSections(selectedClassId),
    enabled: !!selectedClassId && !isTeacherRestricted,
  })

  // 4. Fetch Student History Report
  const {
    data: studentReport = [],
    isLoading: isReportLoading,
  } = useQuery({
    queryKey: ['student-attendance-report', activeYearId, selectedClassId, selectedSectionId, startDate, endDate],
    queryFn: () =>
      attendanceApi.getStudentReport({
        academic_year: activeYearId,
        class_id: selectedClassId,
        section_id: selectedSectionId,
        start_date: startDate,
        end_date: endDate,
      }),
    enabled: !!activeYearId,
  })

  // 5. Fetch Daily Summary
  const {
    data: dailySummary,
    isLoading: isSummaryLoading,
  } = useQuery({
    queryKey: ['student-attendance-summary', activeYearId, selectedClassId, selectedSectionId, endDate],
    queryFn: () =>
      attendanceApi.getStudentSummary({
        academic_year: activeYearId,
        date: endDate,
        class_id: selectedClassId,
        section_id: selectedSectionId,
      }),
    enabled: !!activeYearId,
  })

  // Filtered student list by search
  const filteredStudents = useMemo(() => {
    if (!searchTerm.trim()) return studentReport
    const q = searchTerm.toLowerCase()
    return studentReport.filter(
      (s) =>
        s.full_name.toLowerCase().includes(q) ||
        s.admission_number.toLowerCase().includes(q)
    )
  }, [studentReport, searchTerm])

  // CSV Export handler
  const handleExportCsv = async () => {
    try {
      const blob = await attendanceApi.exportStudentCsv({
        academic_year: activeYearId,
        class_id: selectedClassId,
        section_id: selectedSectionId,
        start_date: startDate,
        end_date: endDate,
      })
      const url = window.URL.createObjectURL(new Blob([blob]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `student_attendance_report_${startDate}_to_${endDate}.csv`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      showToast.success('Student attendance CSV exported.')
    } catch (e) {
      showToast.error('Failed to export CSV: ' + (e.message || 'Network error'))
    }
  }

  return (
    <div className="space-y-6">
      {/* Filters Card */}
      <div className="bg-background p-5 rounded-xl border border-border shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <h3 className="text-base font-semibold text-foreground">Student Attendance Analytics & Reports</h3>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={handleExportCsv}
            disabled={isReportLoading || studentReport.length === 0}
          >
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Export CSV
          </Button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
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
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground"
            >
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Class & Section Filter */}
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
                  className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground"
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
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                  Class Filter
                </label>
                <AppSelect
                  value={selectedClassId}
                  onChange={(e) => {
                    setSelectedClassId(e.target.value)
                    setSelectedSectionId('')
                  }}
                  className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground"
                >
                  <option value="">All Classes</option>
                  {academicClasses.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.class_grade_name || c.class_grade?.name || 'Class'}
                    </option>
                  ))}
                </AppSelect>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                  Section Filter
                </label>
                <AppSelect
                  value={selectedSectionId}
                  onChange={(e) => setSelectedSectionId(e.target.value)}
                  className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground"
                  disabled={!selectedClassId}
                >
                  <option value="">All Sections</option>
                  {sections.map((s) => (
                    <option key={s.id} value={s.id}>
                      Section {s.name}
                    </option>
                  ))}
                </AppSelect>
              </div>
            </>
          )}

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Start Date
            </label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              End Date
            </label>
            <input
              type="date"
              max={todayStr}
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground"
            />
          </div>
        </div>
      </div>

      {/* Daily Summary Cards */}
      {dailySummary && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-background p-4 rounded-xl border border-border shadow-xs">
            <span className="text-xs font-medium text-muted-foreground block">Total Enrolled</span>
            <span className="text-2xl font-bold text-foreground mt-1 block">{dailySummary.total_enrolled}</span>
            <span className="text-xs text-muted-foreground mt-0.5 block">Across selected context</span>
          </div>

          <div className="bg-background p-4 rounded-xl border border-border shadow-xs">
            <span className="text-xs font-medium text-muted-foreground block">Present on {endDate}</span>
            <span className="text-2xl font-bold text-primary mt-1 block">{dailySummary.total_present}</span>
            <span className="text-xs text-muted-foreground mt-0.5 block">
              {dailySummary.overall_percentage !== null ? `${dailySummary.overall_percentage}% present` : 'Not marked'}
            </span>
          </div>

          <div className="bg-background p-4 rounded-xl border border-border shadow-xs">
            <span className="text-xs font-medium text-muted-foreground block">Absent on {endDate}</span>
            <span className="text-2xl font-bold text-rose-600 mt-1 block">{dailySummary.total_absent}</span>
            <span className="text-xs text-muted-foreground mt-0.5 block">Recorded absences</span>
          </div>

          <div className="bg-background p-4 rounded-xl border border-border shadow-xs">
            <span className="text-xs font-medium text-muted-foreground block">Sections Submitted</span>
            <span className="text-2xl font-bold text-primary mt-1 block">
              {dailySummary.sections_submitted} / {dailySummary.sections_total}
            </span>
            <span className="text-xs text-muted-foreground mt-0.5 block">
              {dailySummary.sections_total - dailySummary.sections_submitted} sections not marked
            </span>
          </div>
        </div>
      )}

      {/* Sub Tabs */}
      <div className="flex border-b border-border gap-4">
        <button
          onClick={() => setActiveSubTab('students')}
          className={`py-2 px-1 text-sm font-semibold border-b-2 cursor-pointer transition-colors ${
            activeSubTab === 'students'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Student Percentage History ({filteredStudents.length})
        </button>
        <button
          onClick={() => setActiveSubTab('daily')}
          className={`py-2 px-1 text-sm font-semibold border-b-2 cursor-pointer transition-colors ${
            activeSubTab === 'daily'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Section Submissions for {endDate} ({dailySummary?.sections?.length || 0})
        </button>
      </div>

      {/* View 1: Student History Table */}
      {activeSubTab === 'students' && (
        <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
          <div className="p-4 border-b border-border flex items-center justify-between">
            <div className="relative w-full max-w-xs">
              <input
                type="text"
                placeholder="Search by student name or admission no..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full text-xs rounded-lg border border-border p-2 pl-8 bg-muted/50 text-foreground focus:bg-background focus:outline-hidden"
              />
              <svg className="w-4 h-4 text-muted-foreground absolute left-2.5 top-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
            <span className="text-xs text-muted-foreground">
              Calculation strictly uses submitted attendance days.
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-foreground">
              <thead className="bg-muted/50 border-b border-border text-xs uppercase tracking-wider text-muted-foreground">
                <tr>
                  <th className="py-3 px-4">Adm No</th>
                  <th className="py-3 px-4">Student Name</th>
                  <th className="py-3 px-4">Class & Section</th>
                  <th className="py-3 px-4 text-center">Recorded Days</th>
                  <th className="py-3 px-4 text-center text-primary">Present</th>
                  <th className="py-3 px-4 text-center text-rose-700">Absent</th>
                  <th className="py-3 px-4 text-center">Attendance %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {isReportLoading ? (
                  <tr>
                    <td colSpan="7" className="text-center py-8 text-muted-foreground">Loading student statistics...</td>
                  </tr>
                ) : filteredStudents.length === 0 ? (
                  <tr>
                    <td colSpan="7" className="text-center py-8 text-muted-foreground">No attendance records found for the selected period.</td>
                  </tr>
                ) : (
                  filteredStudents.map((s) => {
                    const pct = s.attendance_percentage
                    let badgeClass = 'bg-muted text-muted-foreground'
                    if (pct !== null) {
                      if (pct >= 75) badgeClass = 'bg-primary/10 text-primary border border-primary/30'
                      else if (pct >= 60) badgeClass = 'bg-amber-50 text-amber-700 border border-amber-200'
                      else badgeClass = 'bg-rose-50 text-rose-700 border border-rose-200'
                    }

                    return (
                      <tr key={s.student_id} className="hover:bg-muted/50">
                        <td className="py-3 px-4 font-mono text-xs text-muted-foreground">{s.admission_number}</td>
                        <td className="py-3 px-4 font-medium text-foreground">{s.full_name}</td>
                        <td className="py-3 px-4 text-xs text-muted-foreground">{s.class_name} - {s.section_name}</td>
                        <td className="py-3 px-4 text-center font-mono text-xs">{s.total_recorded_days}</td>
                        <td className="py-3 px-4 text-center font-mono text-xs text-primary font-semibold">{s.present_count}</td>
                        <td className="py-3 px-4 text-center font-mono text-xs text-rose-700 font-semibold">{s.absent_count}</td>
                        <td className="py-3 px-4 text-center">
                          <span className={`inline-block px-2.5 py-1 rounded-full text-xs font-semibold ${badgeClass}`}>
                            {pct !== null ? `${pct}%` : 'N/A (No records)'}
                          </span>
                        </td>
                      </tr>
                    )
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* View 2: Section-wise Daily Submissions */}
      {activeSubTab === 'daily' && (
        <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-foreground">
              <thead className="bg-muted/50 border-b border-border text-xs uppercase tracking-wider text-muted-foreground">
                <tr>
                  <th className="py-3 px-4">Class</th>
                  <th className="py-3 px-4">Section</th>
                  <th className="py-3 px-4">Status on {endDate}</th>
                  <th className="py-3 px-4 text-center">Enrolled</th>
                  <th className="py-3 px-4 text-center text-primary">Present</th>
                  <th className="py-3 px-4 text-center text-rose-700">Absent</th>
                  <th className="py-3 px-4 text-center">Section %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {isSummaryLoading ? (
                  <tr>
                    <td colSpan="7" className="text-center py-8 text-muted-foreground">Loading daily section matrix...</td>
                  </tr>
                ) : !dailySummary?.sections?.length ? (
                  <tr>
                    <td colSpan="7" className="text-center py-8 text-muted-foreground">No sections found for this academic year.</td>
                  </tr>
                ) : (
                  dailySummary.sections.map((sec) => (
                    <tr key={sec.section_id} className="hover:bg-muted/50">
                      <td className="py-3 px-4 font-medium text-foreground">{sec.class_name}</td>
                      <td className="py-3 px-4">Section {sec.section_name}</td>
                      <td className="py-3 px-4">
                        <span
                          className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                            sec.status === 'SUBMITTED'
                              ? 'bg-primary/10 text-primary border border-primary/30'
                              : 'bg-amber-50 text-amber-700 border border-amber-200'
                          }`}
                        >
                          <span
                            className={`w-1.5 h-1.5 rounded-full ${
                              sec.status === 'SUBMITTED' ? 'bg-emerald-500' : 'bg-amber-500'
                            }`}
                          />
                          {sec.status === 'SUBMITTED' ? 'Submitted' : 'Not Marked'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-center font-mono text-xs">{sec.enrolled_count}</td>
                      <td className="py-3 px-4 text-center font-mono text-xs text-primary font-semibold">{sec.present_count}</td>
                      <td className="py-3 px-4 text-center font-mono text-xs text-rose-700 font-semibold">{sec.absent_count}</td>
                      <td className="py-3 px-4 text-center">
                        <span className="text-xs font-medium text-foreground">
                          {sec.attendance_percentage !== null ? `${sec.attendance_percentage}%` : '—'}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

