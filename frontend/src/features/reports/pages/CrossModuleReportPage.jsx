import { useState } from 'react'
import { useParams, useSearchParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import reportsApi from '../api/reportsApi'
import PaginationBar from '../../exams/components/PaginationBar'

import AppSelect from '@/components/ui/AppSelect'
const PDF_SUPPORTED = new Set(['student-360', 'class-360', 'annual-review', 'parent-summary'])

const REPORT_TITLES = {
  'student-360': 'Student 360° Report',
  'class-360': 'Class 360° Report',
  'attendance-fees-correlation': 'Attendance & Fees Correlation',
  'performance-fees-correlation': 'Performance & Fees Correlation',
  'teacher-activity-summary': 'Teacher Activity Summary',
  'annual-review': 'Annual Institutional Review',
  'parent-summary': 'Parent Family Summary',
}

export default function CrossModuleReportPage() {
  const { reportSlug } = useParams()
  const [searchParams] = useSearchParams()
  const { user, roles } = useAuth()

  const [academicYear, setAcademicYear] = useState('')
  const [classId, setClassId] = useState('')
  const [studentId, setStudentId] = useState(searchParams.get('student_id') || '')
  const [examId, setExamId] = useState('')
  const [parentId, setParentId] = useState('')
  const [attThreshold, setAttThreshold] = useState('75')
  const [minOutstanding, setMinOutstanding] = useState('1')
  const [page, setPage] = useState(1)

  const isPortal = roles.some((r) => ['Student', 'Guardian', 'Parent'].includes(r))

  const { data: years = [] } = useQuery({ queryKey: ['rep-years'], queryFn: reportsApi.getAcademicYears, enabled: !isPortal })
  const { data: classes = [] } = useQuery({ queryKey: ['rep-classes', academicYear], queryFn: () => reportsApi.getAcademicClasses(academicYear ? { academic_year: academicYear } : {}), enabled: !isPortal })
  const { data: exams = [] } = useQuery({ queryKey: ['rep-exams', academicYear], queryFn: () => reportsApi.getExams(academicYear ? { academic_year: academicYear } : {}), enabled: reportSlug === 'performance-fees-correlation' })
  const { data: students = [] } = useQuery({ queryKey: ['rep-students'], queryFn: () => reportsApi.getStudents(), enabled: reportSlug === 'student-360' && !isPortal })
  const { data: guardians = [] } = useQuery({ queryKey: ['rep-guardians'], queryFn: () => reportsApi.getGuardians(), enabled: reportSlug === 'parent-summary' && !isPortal })

  const queryParams = { page }
  if (academicYear) queryParams.academic_year = academicYear
  if (classId) queryParams.class_id = classId
  if (reportSlug === 'student-360' && (studentId || user?.student_id)) queryParams.student_id = studentId || user?.student_id
  if (reportSlug === 'performance-fees-correlation' && examId) queryParams.exam_id = examId
  if (reportSlug === 'parent-summary' && parentId) queryParams.parent_id = parentId
  if (reportSlug === 'attendance-fees-correlation') {
    queryParams.attendance_threshold_pct = attThreshold
    queryParams.min_outstanding_paise = minOutstanding
  }
  if (reportSlug === 'performance-fees-correlation') {
    queryParams.min_outstanding_paise = minOutstanding
  }

  const ready =
    (reportSlug === 'student-360' && Boolean(queryParams.student_id)) ||
    (reportSlug === 'class-360' && Boolean(classId)) ||
    (reportSlug === 'parent-summary' && (isPortal || Boolean(parentId))) ||
    ['attendance-fees-correlation', 'performance-fees-correlation', 'teacher-activity-summary', 'annual-review'].includes(reportSlug)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['cross-report', reportSlug, queryParams],
    queryFn: () => reportsApi.getReport(reportSlug, queryParams),
    enabled: ready,
  })

  const rows = data?.rows || []
  const columns = rows.length > 0 ? Object.keys(rows[0]) : []

  return (
    <div className="space-y-6">
      <div className="bg-background p-5 rounded-2xl border border-border flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link to="/reports" className="text-xs font-semibold text-primary hover:underline">← Back to Reports Index</Link>
          <div className="flex items-center gap-2 mt-1">
            <h1 className="text-xl font-bold text-foreground">{REPORT_TITLES[reportSlug] || reportSlug}</h1>
            {(reportSlug === 'performance-fees-correlation' || data?.sensitive) && (
              <span className="px-2.5 py-0.5 text-[11px] font-bold uppercase rounded-full bg-rose-100 text-rose-700 border border-rose-200">
                Sensitive
              </span>
            )}
          </div>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            disabled={!ready}
            onClick={() => reportsApi.exportReport(reportSlug, queryParams, 'csv')}
            className="px-3 py-2 text-xs font-semibold bg-muted border border-border rounded-lg disabled:opacity-40"
          >
            Export CSV ↓
          </button>
          {PDF_SUPPORTED.has(reportSlug) && (
            <button
              type="button"
              disabled={!ready}
              onClick={() => reportsApi.exportReport(reportSlug, queryParams, 'pdf')}
              className="px-3 py-2 text-xs font-semibold bg-primary text-white rounded-lg disabled:opacity-40"
            >
              Export PDF ↓
            </button>
          )}
        </div>
      </div>

      {reportSlug === 'performance-fees-correlation' && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 font-medium">
          Sensitive Report — Restricted to School Admin only. CSV export excludes student names and exports admission numbers only.
        </div>
      )}

      {/* Per-Report Filters */}
      <div className="bg-background p-4 rounded-2xl border border-border flex flex-wrap gap-3 items-center">
        {!isPortal && ['student-360', 'class-360', 'attendance-fees-correlation', 'teacher-activity-summary', 'annual-review'].includes(reportSlug) && (
          <AppSelect value={academicYear} onChange={(e) => { setAcademicYear(e.target.value); setPage(1) }} className="px-3 py-2 text-xs border rounded-lg">
            <option value="">All / Current Academic Year</option>
            {years.map((y) => <option key={y.id} value={y.id}>{y.name}</option>)}
          </AppSelect>
        )}
        {['class-360', 'attendance-fees-correlation', 'performance-fees-correlation'].includes(reportSlug) && (
          <AppSelect value={classId} onChange={(e) => { setClassId(e.target.value); setPage(1) }} className="px-3 py-2 text-xs border rounded-lg">
            <option value="">{reportSlug === 'class-360' ? 'Select Class (Required)' : 'All Classes'}</option>
            {classes.map((c) => <option key={c.id} value={c.id}>{c.class_grade_name}</option>)}
          </AppSelect>
        )}
        {reportSlug === 'student-360' && !isPortal && (
          <AppSelect value={studentId} onChange={(e) => { setStudentId(e.target.value); setPage(1) }} className="px-3 py-2 text-xs border rounded-lg">
            <option value="">Select Student (Required)</option>
            {students.map((s) => <option key={s.id} value={s.id}>{s.full_name} ({s.admission_number})</option>)}
          </AppSelect>
        )}
        {reportSlug === 'parent-summary' && !isPortal && (
          <AppSelect value={parentId} onChange={(e) => { setParentId(e.target.value); setPage(1) }} className="px-3 py-2 text-xs border rounded-lg">
            <option value="">Select Parent (Required)</option>
            {guardians.map((g) => <option key={g.id} value={g.id}>{g.full_name} ({g.mobile_number})</option>)}
          </AppSelect>
        )}
        {reportSlug === 'performance-fees-correlation' && (
          <AppSelect value={examId} onChange={(e) => { setExamId(e.target.value); setPage(1) }} className="px-3 py-2 text-xs border rounded-lg">
            <option value="">Latest Exam</option>
            {exams.map((ex) => <option key={ex.id} value={ex.id}>{ex.name}</option>)}
          </AppSelect>
        )}
        {reportSlug === 'attendance-fees-correlation' && (
          <input type="number" value={attThreshold} onChange={(e) => { setAttThreshold(e.target.value); setPage(1) }} placeholder="Attendance < %" className="w-32 px-3 py-2 text-xs border rounded-lg" />
        )}
        {['attendance-fees-correlation', 'performance-fees-correlation'].includes(reportSlug) && (
          <input type="number" value={minOutstanding} onChange={(e) => { setMinOutstanding(e.target.value); setPage(1) }} placeholder="Min Outstanding (paise)" className="w-40 px-3 py-2 text-xs border rounded-lg" />
        )}
      </div>

      {data?.summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {Object.entries(data.summary).map(([k, v]) => (
            <div key={k} className="bg-background p-4 rounded-xl border border-border">
              <div className="text-[11px] uppercase text-muted-foreground font-semibold">{k.replace(/_/g, ' ')}</div>
              <div className="text-lg font-bold text-foreground mt-1">{String(v)}</div>
            </div>
          ))}
        </div>
      )}

      <div className="bg-background rounded-2xl border border-border overflow-x-auto">
        {!ready ? (
          <div className="p-8 text-center text-xs text-muted-foreground">Select the required filter above to load the report.</div>
        ) : isLoading ? (
          <div className="p-8 text-center text-xs text-muted-foreground">Loading report...</div>
        ) : isError ? (
          <div className="p-6 text-xs text-rose-700">{error?.response?.data?.detail || 'Access denied or failed to load report.'}</div>
        ) : rows.length === 0 ? (
          <div className="p-8 text-center text-xs text-muted-foreground">No data matches the selected filters.</div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
              <tr>
                {columns.map((c) => <th key={c} className="py-3 px-4">{c.replace(/_/g, ' ')}</th>)}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r, i) => (
                <tr key={i}>
                  {columns.map((c) => <td key={c} className="py-2.5 px-4">{r[c] === null || r[c] === undefined ? '—' : String(r[c])}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <PaginationBar
          page={data?.page ?? page}
          totalPages={data?.total_pages ?? 1}
          count={data?.count ?? 0}
          hasPrev={Boolean(data?.has_previous)}
          hasNext={Boolean(data?.has_next)}
          onPageChange={setPage}
        />
      </div>
    </div>
  )
}
