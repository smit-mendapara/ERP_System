import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Info, Download, X } from 'lucide-react'
import { useAuth } from '../../auth/context/AuthContext'
import examsApi from '../api/examsApi'
import showToast from '@/utils/toast'
import PaginationBar from '../components/PaginationBar'
import MarksMatrixGrid from '../components/MarksMatrixGrid'

import AppSelect from '@/components/ui/AppSelect'
const TABS = [
  { id: 'exams', label: 'Exams & Schedules' },
  { id: 'types', label: 'Exam Types' },
  { id: 'grades', label: 'Grade Schemes' },
  { id: 'marks', label: 'Marks Entry & CSV' },
  { id: 'publish', label: 'Publish & Report Cards' },
  { id: 'reports', label: 'Reports' },
]

const REPORT_OPTIONS = [
  { value: 'class-result-sheet', label: 'Class Result Sheet' },
  { value: 'detailed-class-result-sheet', label: 'Detailed Class Result Sheet' },
  { value: 'subject-class-performance', label: 'Subject-wise Class Performance' },
  { value: 'subject-performance', label: 'Subject Performance' },
  { value: 'grade-distribution', label: 'Grade Distribution' },
  { value: 'failed-students', label: 'Failed Students' },
  { value: 'top-rankers', label: 'Top Rankers' },
  { value: 'publishing-log', label: 'Publishing Log' },
  { value: 'report-card-register', label: 'Report Card Register' },
  { value: 'student-history', label: 'Student Report Card History' },
]

export default function ExamManagementPage() {
  const { roles } = useAuth()
  const isAdmin = roles.some((r) => ['School Admin', 'Admin'].includes(r))
  const qc = useQueryClient()

  const [activeTab, setActiveTab] = useState('exams')
  const [selectedYear, setSelectedYear] = useState('')
  const [selectedExamId, setSelectedExamId] = useState('')
  const [selectedClassId, setSelectedClassId] = useState('')
  const [selectedSubjectId, setSelectedSubjectId] = useState('')
  const [marksEntryMode, setMarksEntryMode] = useState('matrix')
  const [reportSubjectId, setReportSubjectId] = useState('')
  const [editingScheduleId, setEditingScheduleId] = useState(null)
  const [showCsvInfoModal, setShowCsvInfoModal] = useState(false)

  // Exam form
  const [examForm, setExamForm] = useState({ exam_type: '', name: '', start_date: '', end_date: '', notes: '' })
  // Exam Type form
  const [typeForm, setTypeForm] = useState({ name: '', description: '' })
  // Schedule form
  const [schForm, setSchForm] = useState({
    subject: '', is_counting: true, theory_max_marks: 100, theory_pass_marks: 33,
    practical_max_marks: '', practical_pass_marks: '', exam_date: '', duration_minutes: 180,
  })
  // Grade scheme form
  const [gsName, setGsName] = useState('Standard Grading')
  const [gsShowGrades, setGsShowGrades] = useState(true)
  const [gsShowPct, setGsShowPct] = useState(true)
  const [gsEntries, setGsEntries] = useState([
    { grade_letter: 'A+', description_label: 'Outstanding', min_percentage: '90' },
    { grade_letter: 'A', description_label: 'Excellent', min_percentage: '80' },
    { grade_letter: 'B', description_label: 'Good', min_percentage: '60' },
    { grade_letter: 'C', description_label: 'Average', min_percentage: '33' },
    { grade_letter: 'F', description_label: 'Fail', min_percentage: '0' },
  ])
  // Marks grid draft
  const [marksDraft, setMarksDraft] = useState({})
  const [csvErrors, setCsvErrors] = useState([])
  // Preview modal
  const [previewHtml, setPreviewHtml] = useState('')
  // Reports & pagination
  const [reportType, setReportType] = useState('class-result-sheet')
  const [historyStudentId, setHistoryStudentId] = useState('')
  const [examPage, setExamPage] = useState(1)
  const [schedulePage, setSchedulePage] = useState(1)
  const [typePage, setTypePage] = useState(1)
  const [gradePage, setGradePage] = useState(1)
  const [marksPage, setMarksPage] = useState(1)
  const [publishPreviewPage, setPublishPreviewPage] = useState(1)
  const [reportPage, setReportPage] = useState(1)

  const { data: years = [] } = useQuery({ queryKey: ['academic-years'], queryFn: examsApi.getAcademicYears })
  const { data: classes = [] } = useQuery({
    queryKey: ['academic-classes', selectedYear],
    queryFn: () => examsApi.getAcademicClasses(selectedYear ? { academic_year: selectedYear } : {}),
    enabled: Boolean(selectedYear),
  })
  const { data: subjects = [] } = useQuery({ queryKey: ['subjects'], queryFn: () => examsApi.getSubjects() })
  const { data: assignedSubjects = [] } = useQuery({
    queryKey: ['subjects', selectedClassId],
    queryFn: () => examsApi.getSubjects({ academic_class: selectedClassId }),
    enabled: Boolean(selectedClassId),
  })
  const { data: examTypes = [] } = useQuery({ queryKey: ['exam-types'], queryFn: examsApi.getExamTypes })
  const { data: examTypesPage } = useQuery({
    queryKey: ['exam-types-page', typePage],
    queryFn: () => examsApi.getExamTypesPage({ page: typePage }),
    enabled: activeTab === 'types',
  })
  const { data: exams = [] } = useQuery({
    queryKey: ['exams', selectedYear],
    queryFn: () => examsApi.getExams(selectedYear ? { academic_year: selectedYear } : {}),
  })
  const { data: examsPageData } = useQuery({
    queryKey: ['exams-page', selectedYear, examPage],
    queryFn: () => examsApi.getExamsPage({ ...(selectedYear ? { academic_year: selectedYear } : {}), page: examPage }),
    enabled: activeTab === 'exams',
  })
  const { data: schedulesPageData } = useQuery({
    queryKey: ['exam-schedules', selectedExamId, selectedClassId, schedulePage],
    queryFn: () =>
      examsApi.getSchedulesPage(selectedExamId, {
        ...(selectedClassId ? { class_id: selectedClassId } : {}),
        page: schedulePage,
      }),
    enabled: Boolean(selectedExamId),
  })
  const { data: classSchedulesData } = useQuery({
    queryKey: ['exam-class-schedules', selectedExamId, selectedClassId],
    queryFn: () =>
      examsApi.getSchedulesPage(selectedExamId, {
        class_id: selectedClassId,
        page_size: 200,
      }),
    enabled: activeTab === 'marks' && Boolean(selectedExamId && selectedClassId),
  })

  const classSubjects = (() => {
    if (!selectedExamId || !selectedClassId) return []
    const assignedIds = new Set((classSchedulesData?.results || []).map((s) => String(s.subject)))
    return subjects.filter((s) => assignedIds.has(String(s.id)))
  })()

  const handleDownloadCsvTemplate = () => {
    const rows = marksGrid?.rows || []
    const hasPractical = marksGrid?.schedule?.practical_max_marks != null
    const headers = ['admission_number', 'student_name', 'is_absent', 'theory_marks']
    if (hasPractical) headers.push('practical_marks')

    const escapeCsv = (val) => {
      const str = val == null ? '' : String(val)
      return /[",\n]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str
    }

    const lines = [headers.join(',')]
    rows.forEach((r) => {
      const d = marksDraft[r.student_id] || {}
      const isAbsent = d.is_absent ?? r.is_absent ? 'true' : 'false'
      const theory = d.theory_marks_obtained ?? r.theory_marks_obtained ?? ''
      const cols = [r.admission_number, r.student_name, isAbsent, theory]
      if (hasPractical) {
        const practical = d.practical_marks_obtained ?? r.practical_marks_obtained ?? ''
        cols.push(practical)
      }
      lines.push(cols.map(escapeCsv).join(','))
    })

    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `marks-template-${selectedClassId}-${selectedSubjectId}.csv`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  const { data: gradeSchemesPageData } = useQuery({
    queryKey: ['grade-schemes', selectedYear, selectedClassId, gradePage],
    queryFn: () =>
      examsApi.getGradeSchemesPage({
        academic_year: selectedYear,
        ...(selectedClassId ? { class_id: selectedClassId } : {}),
        page: gradePage,
      }),
    enabled: activeTab === 'grades' && Boolean(selectedYear),
  })
  const { data: marksGrid, refetch: refetchMarks } = useQuery({
    queryKey: ['marks-grid', selectedExamId, selectedClassId, selectedSubjectId],
    queryFn: () => examsApi.getMarksGrid(selectedExamId, selectedClassId, selectedSubjectId),
    enabled: activeTab === 'marks' && Boolean(selectedExamId && selectedClassId && selectedSubjectId),
  })
  const { data: pubStatus, refetch: refetchPub } = useQuery({
    queryKey: ['pub-status', selectedExamId, selectedClassId],
    queryFn: () => examsApi.getPublicationStatus(selectedExamId, selectedClassId),
    enabled: activeTab === 'publish' && Boolean(selectedExamId && selectedClassId),
  })
  const { data: classResults } = useQuery({
    queryKey: ['class-result-preview', selectedExamId, selectedClassId, publishPreviewPage],
    queryFn: () =>
      examsApi.getReport('class-result-sheet', {
        exam_id: selectedExamId,
        class_id: selectedClassId,
        page: publishPreviewPage,
      }),
    enabled: activeTab === 'publish' && Boolean(selectedExamId && selectedClassId),
  })
  const { data: studentsList = [] } = useQuery({
    queryKey: ['students-lookup'],
    queryFn: () => examsApi.getStudents({ page_size: 100 }),
    enabled: activeTab === 'reports' && reportType === 'student-history',
  })
  const { data: reportData, isLoading: loadingReport } = useQuery({
    queryKey: ['exam-report', reportType, selectedExamId, selectedClassId, historyStudentId, reportSubjectId, reportPage],
    queryFn: () =>
      reportType === 'student-history'
        ? examsApi.getStudentHistory(historyStudentId, { page: reportPage })
        : examsApi.getReport(reportType, {
            ...(selectedExamId ? { exam_id: selectedExamId } : {}),
            ...(selectedClassId ? { class_id: selectedClassId } : {}),
            ...(reportType === 'subject-class-performance' && reportSubjectId ? { subject_id: reportSubjectId } : {}),
            page: reportPage,
          }),
    enabled:
      activeTab === 'reports' &&
      (reportType === 'publishing-log' ||
        (reportType === 'student-history' && Boolean(historyStudentId)) ||
        (reportType === 'subject-class-performance' && Boolean(selectedExamId && selectedClassId && reportSubjectId)) ||
        (reportType !== 'student-history' && reportType !== 'subject-class-performance' && Boolean(selectedExamId))),
  })

  useEffect(() => {
    if (!selectedYear && years.length > 0) {
      const active = years.find((y) => y.is_active) || years[0]
      setSelectedYear(active.id)
    }
  }, [years, selectedYear])

  useEffect(() => {
    if (marksGrid?.rows) {
      const next = {}
      marksGrid.rows.forEach((r) => {
        next[r.student_id] = {
          is_absent: r.is_absent,
          theory_marks_obtained: r.theory_marks_obtained ?? '',
          practical_marks_obtained: r.practical_marks_obtained ?? '',
        }
      })
      setMarksDraft(next)
    }
  }, [marksGrid])

  const notify = (msg) => {
    showToast.success(msg)
  }
  const fail = (err) => {
    const detail = err?.response?.data?.detail || JSON.stringify(err?.response?.data || err.message)
    showToast.error(detail)
  }

  const createExamMut = useMutation({
    mutationFn: () => examsApi.createExam({ ...examForm, academic_year: selectedYear }),
    onSuccess: () => {
      qc.invalidateQueries(['exams'])
      setExamForm({ exam_type: '', name: '', start_date: '', end_date: '', notes: '' })
      notify('Exam created.')
    },
    onError: fail,
  })

  const createTypeMut = useMutation({
    mutationFn: () => examsApi.createExamType(typeForm),
    onSuccess: () => {
      qc.invalidateQueries(['exam-types'])
      setTypeForm({ name: '', description: '' })
      notify('Exam type created.')
    },
    onError: fail,
  })

  const applyAllClassesMut = useMutation({
    mutationFn: () => examsApi.applyToClasses(selectedExamId, { class_ids: classes.map((c) => c.id) }),
    onSuccess: (d) => {
      qc.invalidateQueries(['exam-schedules'])
      notify(`Applied to ${d.classes_processed} class(es), created ${d.created_schedules} schedule(s).`)
    },
    onError: fail,
  })

  const addScheduleMut = useMutation({
    mutationFn: () =>
      examsApi.createSchedule(selectedExamId, {
        class_obj: selectedClassId,
        subject: schForm.subject,
        is_counting: schForm.is_counting,
        theory_max_marks: Number(schForm.theory_max_marks),
        theory_pass_marks: Number(schForm.theory_pass_marks),
        practical_max_marks: schForm.practical_max_marks === '' ? null : Number(schForm.practical_max_marks),
        practical_pass_marks: schForm.practical_pass_marks === '' ? null : Number(schForm.practical_pass_marks),
        exam_date: schForm.exam_date,
        duration_minutes: schForm.duration_minutes ? Number(schForm.duration_minutes) : null,
      }),
    onSuccess: () => {
      qc.invalidateQueries(['exam-schedules'])
      notify('Subject schedule saved.')
    },
    onError: fail,
  })

  const updateScheduleMut = useMutation({
    mutationFn: () =>
      examsApi.updateSchedule(selectedExamId, editingScheduleId, {
        subject: schForm.subject,
        is_counting: schForm.is_counting,
        theory_max_marks: Number(schForm.theory_max_marks),
        theory_pass_marks: Number(schForm.theory_pass_marks),
        practical_max_marks: schForm.practical_max_marks === '' ? null : Number(schForm.practical_max_marks),
        practical_pass_marks: schForm.practical_pass_marks === '' ? null : Number(schForm.practical_pass_marks),
        exam_date: schForm.exam_date,
        duration_minutes: schForm.duration_minutes ? Number(schForm.duration_minutes) : null,
      }),
    onSuccess: () => {
      qc.invalidateQueries(['exam-schedules'])
      setEditingScheduleId(null)
      setSchForm({
        subject: '',
        is_counting: true,
        theory_max_marks: 100,
        theory_pass_marks: 35,
        practical_max_marks: '',
        practical_pass_marks: '',
        exam_date: '',
        duration_minutes: 180,
      })
      notify('Subject schedule updated.')
    },
    onError: fail,
  })

  const deleteScheduleMut = useMutation({
    mutationFn: (scheduleId) => examsApi.deleteSchedule(selectedExamId, scheduleId),
    onSuccess: () => {
      qc.invalidateQueries(['exam-schedules'])
      qc.invalidateQueries(['exam-class-schedules'])
      notify('Subject removed from schedule.')
    },
    onError: fail,
  })

  const saveGradeSchemeMut = useMutation({
    mutationFn: () =>
      examsApi.createGradeScheme({
        academic_year: selectedYear,
        class_obj: selectedClassId,
        name: gsName,
        show_grades: gsShowGrades,
        show_percentage: gsShowPct,
        entries: gsEntries,
      }),
    onSuccess: () => {
      qc.invalidateQueries(['grade-schemes'])
      notify('Grade scheme saved (new active version).')
    },
    onError: fail,
  })

  const saveMarksMut = useMutation({
    mutationFn: () => {
      const rows = Object.entries(marksDraft).map(([student_id, val]) => ({
        student_id,
        is_absent: Boolean(val.is_absent),
        theory_marks_obtained: val.is_absent || val.theory_marks_obtained === '' ? null : Number(val.theory_marks_obtained),
        practical_marks_obtained: val.is_absent || val.practical_marks_obtained === '' ? null : Number(val.practical_marks_obtained),
      }))
      return examsApi.saveMarks(selectedExamId, selectedClassId, selectedSubjectId, rows)
    },
    onSuccess: (d) => {
      refetchMarks()
      notify(`Saved ${d.saved_count} mark(s).`)
    },
    onError: fail,
  })

  const handleCsvUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setCsvErrors([])
    try {
      const res = await examsApi.importMarksCsv(selectedExamId, selectedClassId, selectedSubjectId, file)
      refetchMarks()
      notify(`Imported ${res.saved_count} mark(s) from CSV.`)
    } catch (err) {
      if (err?.response?.data?.errors) {
        setCsvErrors(err.response.data.errors)
      }
      fail(err)
    } finally {
      e.target.value = ''
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 bg-background p-4 rounded-2xl border border-border">
        <div>
          <h1 className="text-xl font-bold text-foreground">Examination Management</h1>
          <p className="text-xs text-muted-foreground">Schedules, grading, marks, class-wide publication &amp; report cards</p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <AppSelect
            value={selectedYear}
            onChange={(e) => { setSelectedYear(e.target.value); setSelectedClassId(''); setSelectedExamId('') }}
            className="px-3 py-2 text-xs border border-border rounded-lg bg-background"
          >
            <option value="">Select Year</option>
            {years.map((y) => <option key={y.id} value={y.id}>{y.name}</option>)}
          </AppSelect>
          <AppSelect
            value={selectedExamId}
            onChange={(e) => setSelectedExamId(e.target.value)}
            className="px-3 py-2 text-xs border border-border rounded-lg bg-background"
          >
            <option value="">Select Exam</option>
            {exams.map((ex) => <option key={ex.id} value={ex.id}>{ex.name} ({ex.status})</option>)}
          </AppSelect>
          <AppSelect
            value={selectedClassId}
            onChange={(e) => setSelectedClassId(e.target.value)}
            className="px-3 py-2 text-xs border border-border rounded-lg bg-background"
          >
            <option value="">Select Class</option>
            {classes.map((c) => <option key={c.id} value={c.id}>{c.class_grade_name || c.name}</option>)}
          </AppSelect>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-border pb-2">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setActiveTab(t.id)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition ${
              activeTab === t.id ? 'bg-primary text-white' : 'bg-background text-muted-foreground border border-border hover:bg-muted/50'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'exams' && (
        <div className="space-y-6">
          {isAdmin && (
            <div className="bg-background p-5 rounded-2xl border border-border space-y-3">
              <h2 className="text-sm font-bold text-foreground">Create Exam</h2>
              <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
                <AppSelect
                  value={examForm.exam_type}
                  onChange={(e) => setExamForm({ ...examForm, exam_type: e.target.value })}
                  className="px-3 py-2 text-xs border border-border rounded-lg"
                >
                  <option value="">Exam Type</option>
                  {examTypes.filter((et) => et.is_active).map((et) => <option key={et.id} value={et.id}>{et.name}</option>)}
                </AppSelect>
                <input
                  placeholder="Exam Name (e.g. Half-Yearly 2026-27)"
                  value={examForm.name}
                  onChange={(e) => setExamForm({ ...examForm, name: e.target.value })}
                  className="px-3 py-2 text-xs border border-border rounded-lg"
                />
                <input type="date" value={examForm.start_date} onChange={(e) => setExamForm({ ...examForm, start_date: e.target.value })} className="px-3 py-2 text-xs border border-border rounded-lg" />
                <input type="date" value={examForm.end_date} onChange={(e) => setExamForm({ ...examForm, end_date: e.target.value })} className="px-3 py-2 text-xs border border-border rounded-lg" />
                <button
                  type="button"
                  onClick={() => createExamMut.mutate()}
                  disabled={!selectedYear || !examForm.exam_type || !examForm.name}
                  className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg disabled:opacity-50"
                >
                  Create Exam
                </button>
              </div>
            </div>
          )}

          <div className="bg-background rounded-2xl border border-border overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-muted/50 border-b border-border text-muted-foreground uppercase">
                <tr>
                  <th className="py-3 px-4">Exam</th>
                  <th className="py-3 px-4">Type</th>
                  <th className="py-3 px-4">Dates</th>
                  <th className="py-3 px-4">Status</th>
                  {isAdmin && <th className="py-3 px-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(examsPageData?.results || []).map((ex) => (
                  <tr key={ex.id} className={selectedExamId === ex.id ? 'bg-primary/10/40' : ''}>
                    <td className="py-3 px-4 font-semibold">{ex.name}</td>
                    <td className="py-3 px-4">{ex.exam_type_name}</td>
                    <td className="py-3 px-4">{ex.start_date} to {ex.end_date}</td>
                    <td className="py-3 px-4">{ex.status}</td>
                    {isAdmin && (
                      <td className="py-3 px-4 text-right space-x-2">
                        <button type="button" onClick={() => { setSelectedExamId(ex.id); setSchedulePage(1) }} className="text-primary font-semibold hover:underline">Select</button>
                        {ex.status !== 'CANCELLED' && (
                          <button
                            type="button"
                            onClick={async () => {
                              const reason = window.prompt('Enter cancellation reason:')
                              if (!reason) return
                              try { await examsApi.cancelExam(ex.id, reason); qc.invalidateQueries(['exams']); qc.invalidateQueries(['exams-page']); notify('Exam cancelled.') } catch (e) { fail(e) }
                            }}
                            className="text-rose-600 font-semibold hover:underline"
                          >
                            Cancel
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
            <PaginationBar
              page={examPage}
              totalPages={Math.ceil((examsPageData?.count || 0) / 20)}
              count={examsPageData?.count || 0}
              hasPrev={Boolean(examsPageData?.previous)}
              hasNext={Boolean(examsPageData?.next)}
              onPageChange={setExamPage}
            />
          </div>

          {selectedExamId && (
            <div className="bg-background p-5 rounded-2xl border border-border space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-foreground">Subject Schedules</h2>
                {isAdmin && classes.length > 0 && (
                  <button
                    type="button"
                    onClick={() => applyAllClassesMut.mutate()}
                    className="px-3 py-1.5 text-xs font-semibold bg-primary text-white rounded-lg"
                  >
                    Bulk Apply to All Classes
                  </button>
                )}
              </div>
              {isAdmin && selectedClassId && (
                <div className="grid grid-cols-2 md:grid-cols-8 gap-2 items-end bg-muted/50 p-3 rounded-xl">
                  <AppSelect value={schForm.subject} onChange={(e) => setSchForm({ ...schForm, subject: e.target.value })} className="px-2 py-1.5 text-xs border rounded-lg col-span-2" disabled={Boolean(editingScheduleId)}>
                    <option value="">Subject</option>
                    {assignedSubjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </AppSelect>
                  <input type="number" placeholder="Th Max" value={schForm.theory_max_marks} onChange={(e) => setSchForm({ ...schForm, theory_max_marks: e.target.value })} className="px-2 py-1.5 text-xs border rounded-lg" />
                  <input type="number" placeholder="Th Pass" value={schForm.theory_pass_marks} onChange={(e) => setSchForm({ ...schForm, theory_pass_marks: e.target.value })} className="px-2 py-1.5 text-xs border rounded-lg" />
                  <input type="number" placeholder="Pr Max" value={schForm.practical_max_marks} onChange={(e) => setSchForm({ ...schForm, practical_max_marks: e.target.value })} className="px-2 py-1.5 text-xs border rounded-lg" />
                  <input type="number" placeholder="Pr Pass" value={schForm.practical_pass_marks} onChange={(e) => setSchForm({ ...schForm, practical_pass_marks: e.target.value })} className="px-2 py-1.5 text-xs border rounded-lg" />
                  <input type="date" value={schForm.exam_date} onChange={(e) => setSchForm({ ...schForm, exam_date: e.target.value })} className="px-2 py-1.5 text-xs border rounded-lg" />
                  <label className="inline-flex items-center gap-1.5 px-2 py-1.5 text-xs font-medium text-foreground cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(schForm.is_counting)}
                      onChange={(e) => setSchForm({ ...schForm, is_counting: e.target.checked })}
                      className="rounded border-border"
                    />
                    Counting
                  </label>
                  {editingScheduleId ? (
                    <div className="flex gap-1">
                      <button type="button" onClick={() => updateScheduleMut.mutate()} disabled={!schForm.subject || !schForm.exam_date} className="px-3 py-1.5 text-xs font-semibold bg-primary text-white rounded-lg">Update</button>
                      <button
                        type="button"
                        onClick={() => {
                          setEditingScheduleId(null)
                          setSchForm({ subject: '', is_counting: true, theory_max_marks: 100, theory_pass_marks: 35, practical_max_marks: '', practical_pass_marks: '', exam_date: '', duration_minutes: 180 })
                        }}
                        className="px-2 py-1.5 text-xs font-semibold border border-border rounded-lg hover:bg-muted"
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <button type="button" onClick={() => addScheduleMut.mutate()} disabled={!schForm.subject || !schForm.exam_date} className="px-3 py-1.5 text-xs font-semibold bg-primary text-white rounded-lg">Add</button>
                  )}
                </div>
              )}
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
                  <tr>
                    <th className="py-2 px-3">Class</th>
                    <th className="py-2 px-3">Subject</th>
                    <th className="py-2 px-3">Theory (Max/Pass)</th>
                    <th className="py-2 px-3">Practical (Max/Pass)</th>
                    <th className="py-2 px-3">Counting</th>
                    <th className="py-2 px-3">Date</th>
                    {isAdmin && <th className="py-2 px-3 text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(schedulesPageData?.results || []).map((s) => (
                    <tr key={s.id}>
                      <td className="py-2 px-3">{s.class_name}</td>
                      <td className="py-2 px-3 font-medium">{s.subject_name}</td>
                      <td className="py-2 px-3">{s.theory_max_marks} / {s.theory_pass_marks}</td>
                      <td className="py-2 px-3">{s.practical_max_marks != null ? `${s.practical_max_marks} / ${s.practical_pass_marks}` : '—'}</td>
                      <td className="py-2 px-3">{s.is_counting ? 'Yes' : 'Non-counting'}</td>
                      <td className="py-2 px-3">{s.exam_date}</td>
                      {isAdmin && (
                        <td className="py-2 px-3 text-right space-x-2">
                          <button
                            type="button"
                            onClick={() => {
                              setEditingScheduleId(s.id)
                              setSchForm({
                                subject: String(s.subject),
                                is_counting: Boolean(s.is_counting),
                                theory_max_marks: s.theory_max_marks,
                                theory_pass_marks: s.theory_pass_marks,
                                practical_max_marks: s.practical_max_marks ?? '',
                                practical_pass_marks: s.practical_pass_marks ?? '',
                                exam_date: s.exam_date,
                                duration_minutes: s.duration_minutes ?? 180,
                              })
                            }}
                            className="text-primary font-semibold hover:underline"
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              if (window.confirm(`Remove ${s.subject_name} from schedule?`)) {
                                deleteScheduleMut.mutate(s.id)
                              }
                            }}
                            className="text-rose-600 font-semibold hover:underline"
                          >
                            Delete
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
              <PaginationBar
                page={schedulePage}
                totalPages={Math.ceil((schedulesPageData?.count || 0) / 20)}
                count={schedulesPageData?.count || 0}
                hasPrev={Boolean(schedulesPageData?.previous)}
                hasNext={Boolean(schedulesPageData?.next)}
                onPageChange={setSchedulePage}
              />
            </div>
          )}
        </div>
      )}

      {activeTab === 'types' && (
        <div className="space-y-4">
          {isAdmin && (
            <div className="bg-background p-4 rounded-2xl border border-border flex flex-wrap gap-3">
              <input placeholder="Exam Type Name" value={typeForm.name} onChange={(e) => setTypeForm({ ...typeForm, name: e.target.value })} className="px-3 py-2 text-xs border rounded-lg" />
              <input placeholder="Description" value={typeForm.description} onChange={(e) => setTypeForm({ ...typeForm, description: e.target.value })} className="px-3 py-2 text-xs border rounded-lg flex-1" />
              <button type="button" onClick={() => createTypeMut.mutate()} disabled={!typeForm.name} className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg">Add Type</button>
            </div>
          )}
          <div className="bg-background rounded-2xl border border-border overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
                <tr>
                  <th className="py-3 px-4">Code</th>
                  <th className="py-3 px-4">Name</th>
                  <th className="py-3 px-4">Active</th>
                  {isAdmin && <th className="py-3 px-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(examTypesPage?.results || []).map((et) => (
                  <tr key={et.id}>
                    <td className="py-3 px-4 font-mono">{et.code}</td>
                    <td className="py-3 px-4 font-semibold">{et.name}</td>
                    <td className="py-3 px-4">{et.is_active ? 'Active' : 'Inactive'}</td>
                    {isAdmin && (
                      <td className="py-3 px-4 text-right">
                        <button
                          type="button"
                          onClick={async () => { await examsApi.deleteExamType(et.id); qc.invalidateQueries(['exam-types']); qc.invalidateQueries(['exam-types-page']); notify('Exam type updated/removed.') }}
                          className="text-rose-600 font-semibold hover:underline"
                        >
                          {et.is_system ? 'Deactivate' : 'Delete / Deactivate'}
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
            <PaginationBar
              page={typePage}
              totalPages={Math.ceil((examTypesPage?.count || 0) / 20)}
              count={examTypesPage?.count || 0}
              hasPrev={Boolean(examTypesPage?.previous)}
              hasNext={Boolean(examTypesPage?.next)}
              onPageChange={setTypePage}
            />
          </div>
        </div>
      )}

      {activeTab === 'grades' && (
        <div className="space-y-4">
          {isAdmin && !selectedClassId && (
            <div className="bg-amber-50 border border-amber-200 p-4 rounded-2xl text-xs text-amber-800 font-medium">
              Select a Class in the top bar to create or update a grade scheme for that class.
            </div>
          )}
          {isAdmin && selectedClassId && (
            <div className="bg-background p-5 rounded-2xl border border-border space-y-4">
              <div className="flex flex-wrap items-center gap-4">
                <input value={gsName} onChange={(e) => setGsName(e.target.value)} className="px-3 py-2 text-xs border rounded-lg font-semibold" />
                <label className="flex items-center gap-2 text-xs">
                  <input type="checkbox" checked={gsShowGrades} onChange={(e) => setGsShowGrades(e.target.checked)} /> Show Grades
                </label>
                <label className="flex items-center gap-2 text-xs">
                  <input type="checkbox" checked={gsShowPct} onChange={(e) => setGsShowPct(e.target.checked)} /> Show Percentage
                </label>
                <button type="button" onClick={() => saveGradeSchemeMut.mutate()} className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg ml-auto">
                  Save New Scheme Version
                </button>
              </div>
              <div className="space-y-2">
                {gsEntries.map((ent, i) => (
                  <div key={i} className="grid grid-cols-3 gap-2">
                    <input value={ent.grade_letter} onChange={(e) => { const n = [...gsEntries]; n[i].grade_letter = e.target.value; setGsEntries(n) }} placeholder="Grade" className="px-2 py-1.5 text-xs border rounded-lg" />
                    <input value={ent.description_label} onChange={(e) => { const n = [...gsEntries]; n[i].description_label = e.target.value; setGsEntries(n) }} placeholder="Label" className="px-2 py-1.5 text-xs border rounded-lg" />
                    <input value={ent.min_percentage} onChange={(e) => { const n = [...gsEntries]; n[i].min_percentage = e.target.value; setGsEntries(n) }} placeholder="Min %" className="px-2 py-1.5 text-xs border rounded-lg" />
                  </div>
                ))}
              </div>
            </div>
          )}
          <div className="bg-background rounded-2xl border border-border overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
                <tr>
                  <th className="py-3 px-4">Class</th>
                  <th className="py-3 px-4">Name</th>
                  <th className="py-3 px-4">Version</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Entries</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(gradeSchemesPageData?.results || []).map((gs) => (
                  <tr key={gs.id}>
                    <td className="py-3 px-4">{gs.class_name}</td>
                    <td className="py-3 px-4 font-semibold">{gs.name}</td>
                    <td className="py-3 px-4">v{gs.version}</td>
                    <td className="py-3 px-4">{gs.is_active ? 'Active' : 'Archived'}</td>
                    <td className="py-3 px-4">{gs.entries.map((e) => `${e.grade_letter}(>=${e.min_percentage}%)`).join(', ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <PaginationBar
              page={gradePage}
              totalPages={Math.ceil((gradeSchemesPageData?.count || 0) / 20)}
              count={gradeSchemesPageData?.count || 0}
              hasPrev={Boolean(gradeSchemesPageData?.previous)}
              hasNext={Boolean(gradeSchemesPageData?.next)}
              onPageChange={setGradePage}
            />
          </div>
        </div>
      )}

      {activeTab === 'marks' && (
        <div className="space-y-4">
          <div className="bg-background p-4 rounded-2xl border border-border flex flex-wrap items-center gap-3">
            <div className="inline-flex rounded-lg border border-border p-0.5 bg-muted/50">
              <button
                type="button"
                onClick={() => setMarksEntryMode('matrix')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
                  marksEntryMode === 'matrix' ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground'
                }`}
              >
                Spreadsheet Matrix
              </button>
              <button
                type="button"
                onClick={() => setMarksEntryMode('single')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
                  marksEntryMode === 'single' ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground'
                }`}
              >
                Single Subject &amp; CSV
              </button>
            </div>
            {marksEntryMode === 'single' && (
              <>
                <AppSelect value={selectedSubjectId} onChange={(e) => setSelectedSubjectId(e.target.value)} className="px-3 py-2 text-xs border rounded-lg">
                  <option value="">Select Subject</option>
                  {classSubjects.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.code})</option>)}
                </AppSelect>
                {isAdmin && selectedExamId && selectedClassId && selectedSubjectId && (
                  <>
                    <label className="px-3 py-2 text-xs font-semibold bg-muted border border-border rounded-lg cursor-pointer">
                      Import CSV
                      <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
                    </label>
                    <button
                      type="button"
                      onClick={() => setShowCsvInfoModal(true)}
                      title="CSV Format & Template Download"
                      className="p-2 text-muted-foreground hover:text-foreground bg-muted/60 hover:bg-muted border border-border rounded-lg transition-colors"
                    >
                      <Info className="w-4 h-4" />
                    </button>
                    <button type="button" onClick={() => saveMarksMut.mutate()} className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg ml-auto">
                      Save Marks
                    </button>
                  </>
                )}
              </>
            )}
          </div>
          {marksEntryMode === 'matrix' ? (
            selectedExamId && selectedClassId ? (
              <MarksMatrixGrid examId={selectedExamId} classId={selectedClassId} />
            ) : (
              <div className="bg-amber-50 border border-amber-200 p-4 rounded-2xl text-xs text-amber-800 font-medium">
                Select an Exam and a Class to open the Spreadsheet Marks Matrix.
              </div>
            )
          ) : (
            <>
              {csvErrors.length > 0 && (
                <div className="bg-rose-50 border border-rose-200 p-3 rounded-xl text-xs text-rose-800 space-y-1">
                  <p className="font-bold">CSV Validation Errors (no rows saved):</p>
                  {csvErrors.map((er, i) => <div key={i}>Row {er.row} ({er.admission_number}): {er.error}</div>)}
                </div>
              )}
              {marksGrid?.rows && (
            <div className="bg-background rounded-2xl border border-border overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
                  <tr>
                    <th className="py-3 px-4">Adm No</th>
                    <th className="py-3 px-4">Student</th>
                    <th className="py-3 px-4">Section</th>
                    <th className="py-3 px-4">AB</th>
                    <th className="py-3 px-4">Theory (/{marksGrid.schedule.theory_max_marks})</th>
                    {marksGrid.schedule.practical_max_marks != null && (
                      <th className="py-3 px-4">Practical (/{marksGrid.schedule.practical_max_marks})</th>
                    )}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {marksGrid.rows.slice((marksPage - 1) * 20, marksPage * 20).map((r) => {
                    const d = marksDraft[r.student_id] || {}
                    return (
                      <tr key={r.student_id}>
                        <td className="py-2 px-4 font-mono">{r.admission_number}</td>
                        <td className="py-2 px-4 font-medium">{r.student_name}</td>
                        <td className="py-2 px-4">{r.section_name} ({r.section_status})</td>
                        <td className="py-2 px-4">
                          <input
                            type="checkbox"
                            disabled={!isAdmin}
                            checked={Boolean(d.is_absent)}
                            onChange={(e) => setMarksDraft({ ...marksDraft, [r.student_id]: { ...d, is_absent: e.target.checked, theory_marks_obtained: '', practical_marks_obtained: '' } })}
                          />
                        </td>
                        <td className="py-2 px-4">
                          <input
                            type="number"
                            disabled={!isAdmin || Boolean(d.is_absent)}
                            value={d.theory_marks_obtained ?? ''}
                            onChange={(e) => setMarksDraft({ ...marksDraft, [r.student_id]: { ...d, theory_marks_obtained: e.target.value } })}
                            className="w-24 px-2 py-1 border rounded"
                          />
                        </td>
                        {marksGrid.schedule.practical_max_marks != null && (
                          <td className="py-2 px-4">
                            <input
                              type="number"
                              disabled={!isAdmin || Boolean(d.is_absent)}
                              value={d.practical_marks_obtained ?? ''}
                              onChange={(e) => setMarksDraft({ ...marksDraft, [r.student_id]: { ...d, practical_marks_obtained: e.target.value } })}
                              className="w-24 px-2 py-1 border rounded"
                            />
                          </td>
                        )}
                      </tr>
                    )
                  })}
                </tbody>
              </table>
              <PaginationBar
                page={marksPage}
                totalPages={Math.ceil(marksGrid.rows.length / 20)}
                count={marksGrid.rows.length}
                hasPrev={marksPage > 1}
                hasNext={marksPage * 20 < marksGrid.rows.length}
                onPageChange={setMarksPage}
              />
            </div>
          )}
            </>
          )}
        </div>
      )}

      {activeTab === 'publish' && (
        <div className="space-y-4">
          {pubStatus && (
            <div className="bg-background p-5 rounded-2xl border border-border space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-sm font-bold text-foreground">{pubStatus.class_name} — Class State: <span className="text-primary">{pubStatus.class_state}</span></h2>
                </div>
                {isAdmin && (
                  <div className="flex gap-2">
                    <button
                      type="button"
                      disabled={!pubStatus.can_publish}
                      onClick={async () => {
                        if (!window.confirm('Publishing will release results to parents and students. Continue?')) return
                        try { const res = await examsApi.publishClass(selectedExamId, selectedClassId); refetchPub(); notify(`Published ${res.published_sections} section(s) and generated ${res.report_cards_generated} report cards.`) } catch (e) { fail(e) }
                      }}
                      className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg disabled:opacity-40"
                    >
                      Publish All Sections
                    </button>
                    {pubStatus.can_unpublish && (
                      <button
                        type="button"
                        onClick={async () => {
                          const reason = window.prompt('Enter reason to unpublish this class:')
                          if (!reason) return
                          try { await examsApi.unpublishClass(selectedExamId, selectedClassId, reason); refetchPub(); notify('Class unpublished.') } catch (e) { fail(e) }
                        }}
                        className="px-4 py-2 text-xs font-semibold bg-rose-600 text-white rounded-lg"
                      >
                        Unpublish Class
                      </button>
                    )}
                  </div>
                )}
              </div>
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
                  <tr>
                    <th className="py-2 px-3">Section</th>
                    <th className="py-2 px-3">Status</th>
                    <th className="py-2 px-3">Marked Done By</th>
                    {isAdmin && <th className="py-2 px-3 text-right">Admin Override</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {pubStatus.sections.map((s) => (
                    <tr key={s.section_id}>
                      <td className="py-2 px-3 font-semibold">Section {s.section_name}</td>
                      <td className="py-2 px-3">{s.status}</td>
                      <td className="py-2 px-3">{s.marked_done_by || '—'}</td>
                      {isAdmin && (
                        <td className="py-2 px-3 text-right space-x-2">
                          {s.status === 'IN_PROGRESS' && (
                            <button
                              type="button"
                              onClick={async () => {
                                const reason = window.prompt('Reason for marking Done on behalf:')
                                if (!reason) return
                                try { await examsApi.markDoneOnBehalf(selectedExamId, s.section_id, reason); refetchPub(); notify('Marked Done on behalf.') } catch (e) { fail(e) }
                              }}
                              className="text-primary font-semibold hover:underline"
                            >
                              Mark Done on Behalf
                            </button>
                          )}
                          {s.status === 'READY' && (
                            <button
                              type="button"
                              onClick={async () => {
                                const reason = window.prompt('Reason for reverting Done on behalf:')
                                if (!reason) return
                                try { await examsApi.revertDoneOnBehalf(selectedExamId, s.section_id, reason); refetchPub(); notify('Reverted Done on behalf.') } catch (e) { fail(e) }
                              }}
                              className="text-amber-600 font-semibold hover:underline"
                            >
                              Revert Done
                            </button>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {classResults?.rows?.length > 0 && (
            <div className="bg-background rounded-2xl border border-border overflow-hidden">
              <div className="px-4 py-3 border-b font-bold text-xs text-foreground">Student Report Card Previews</div>
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
                  <tr>
                    <th className="py-2 px-4">Adm No</th>
                    <th className="py-2 px-4">Student</th>
                    <th className="py-2 px-4">Section</th>
                    <th className="py-2 px-4">%</th>
                    <th className="py-2 px-4">Rank</th>
                    <th className="py-2 px-4">Result</th>
                    <th className="py-2 px-4 text-right">Preview / PDF</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {classResults.rows.map((r) => (
                    <tr key={r.student_id}>
                      <td className="py-2 px-4 font-mono">{r.admission_number}</td>
                      <td className="py-2 px-4 font-semibold">{r.student_name}</td>
                      <td className="py-2 px-4">{r.section_name}</td>
                      <td className="py-2 px-4">{r.percentage}%</td>
                      <td className="py-2 px-4">#{r.rank}</td>
                      <td className="py-2 px-4">{r.result}</td>
                      <td className="py-2 px-4 text-right space-x-3">
                        <button
                          type="button"
                          onClick={async () => {
                            const d = await examsApi.previewReportCard(selectedExamId, selectedClassId, r.student_id)
                            setPreviewHtml(d.html)
                          }}
                          className="text-primary font-semibold hover:underline"
                        >
                          Preview
                        </button>
                        <button
                          type="button"
                          onClick={() => examsApi.downloadAdminReportCardPdf(selectedExamId, selectedClassId, r.student_id, r.admission_number)}
                          className="text-primary font-semibold hover:underline"
                        >
                          PDF ↓
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <PaginationBar
                page={classResults.page ?? publishPreviewPage}
                totalPages={classResults.total_pages ?? 1}
                count={classResults.count ?? 0}
                hasPrev={Boolean(classResults.has_previous)}
                hasNext={Boolean(classResults.has_next)}
                onPageChange={setPublishPreviewPage}
              />
            </div>
          )}
        </div>
      )}

      {activeTab === 'reports' && (
        <div className="space-y-4">
          <div className="bg-background p-4 rounded-2xl border border-border flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2 items-center">
              <AppSelect value={reportType} onChange={(e) => { setReportType(e.target.value); setReportPage(1) }} className="px-3 py-2 text-xs border rounded-lg font-semibold">
                {REPORT_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </AppSelect>
              {reportType === 'subject-class-performance' && (
                <AppSelect value={reportSubjectId} onChange={(e) => { setReportSubjectId(e.target.value); setReportPage(1) }} className="px-3 py-2 text-xs border rounded-lg">
                  <option value="">Select Subject</option>
                  {subjects.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.code})</option>)}
                </AppSelect>
              )}
              {reportType === 'student-history' && (
                <AppSelect value={historyStudentId} onChange={(e) => { setHistoryStudentId(e.target.value); setReportPage(1) }} className="px-3 py-2 text-xs border rounded-lg">
                  <option value="">Select Student</option>
                  {studentsList.map((st) => <option key={st.id} value={st.id}>{st.full_name} ({st.admission_number})</option>)}
                </AppSelect>
              )}
            </div>
            <div className="flex gap-2">
              {reportType !== 'student-history' && (
                <button
                  type="button"
                  onClick={() =>
                    examsApi.exportReportCsv(reportType, {
                      ...(selectedExamId ? { exam_id: selectedExamId } : {}),
                      ...(selectedClassId ? { class_id: selectedClassId } : {}),
                      ...(reportType === 'subject-class-performance' && reportSubjectId ? { subject_id: reportSubjectId } : {}),
                    })
                  }
                  className="px-3 py-2 text-xs font-semibold bg-muted border border-border rounded-lg"
                >
                  Export CSV ↓
                </button>
              )}
              {['class-result-sheet', 'detailed-class-result-sheet', 'subject-class-performance', 'report-card-register'].includes(reportType) && (
                <button
                  type="button"
                  onClick={() =>
                    examsApi.exportReportPdf(reportType, {
                      ...(selectedExamId ? { exam_id: selectedExamId } : {}),
                      ...(selectedClassId ? { class_id: selectedClassId } : {}),
                      ...(reportType === 'subject-class-performance' && reportSubjectId ? { subject_id: reportSubjectId } : {}),
                    })
                  }
                  className="px-3 py-2 text-xs font-semibold bg-primary text-white rounded-lg"
                >
                  Export PDF ↓
                </button>
              )}
            </div>
          </div>

          <div className="bg-background rounded-2xl border border-border overflow-x-auto">
            {loadingReport ? (
              <div className="p-6 text-xs text-muted-foreground">Loading report...</div>
            ) : !reportData?.rows?.length ? (
              <div className="p-6 text-xs text-muted-foreground">No rows available. Select an exam or student above.</div>
            ) : (
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
                  <tr>
                    {Object.keys(reportData.rows[0]).map((k) => <th key={k} className="py-3 px-4">{k.replace(/_/g, ' ')}</th>)}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {reportData.rows.map((row, idx) => (
                    <tr key={idx}>
                      {Object.values(row).map((val, cIdx) => (
                        <td key={cIdx} className="py-2.5 px-4">{val === null || val === undefined ? '—' : String(val)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            <PaginationBar
              page={reportData?.page ?? reportPage}
              totalPages={reportData?.total_pages ?? 1}
              count={reportData?.count ?? 0}
              hasPrev={Boolean(reportData?.has_previous)}
              hasNext={Boolean(reportData?.has_next)}
              onPageChange={setReportPage}
            />
          </div>
        </div>
      )}

      {previewHtml && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-background rounded-2xl max-w-4xl w-full max-h-[90vh] flex flex-col overflow-hidden">
            <div className="px-5 py-3 border-b flex items-center justify-between">
              <span className="font-bold text-sm">Report Card Preview</span>
              <button type="button" onClick={() => setPreviewHtml('')} className="text-xs font-semibold text-muted-foreground hover:text-foreground">Close ✕</button>
            </div>
            <iframe title="Report Card Preview" srcDoc={previewHtml} className="w-full h-[75vh] border-0" />
          </div>
        </div>
      )}

      {showCsvInfoModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-background rounded-2xl border border-border max-w-lg w-full p-5 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <h3 className="text-sm font-bold text-foreground">Marks CSV Import Format</h3>
              <button
                type="button"
                onClick={() => setShowCsvInfoModal(false)}
                className="p-1 text-muted-foreground hover:text-foreground rounded-lg"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="text-xs text-muted-foreground space-y-2">
              <p>Upload a UTF-8 <code className="px-1 py-0.5 bg-muted rounded">.csv</code> file with the following columns:</p>
              <ul className="list-disc pl-5 space-y-1 text-foreground">
                <li><strong>admission_number</strong> (required) — Student&apos;s admission number.</li>
                <li><strong>is_absent</strong> (optional) — <code className="px-1 bg-muted rounded">true</code> / <code className="px-1 bg-muted rounded">false</code> (or <code className="px-1 bg-muted rounded">1</code> / <code className="px-1 bg-muted rounded">0</code>).</li>
                <li><strong>theory_marks</strong> (optional) — Numeric marks (or <code className="px-1 bg-muted rounded">AB</code> for absent).</li>
                {marksGrid?.schedule?.practical_max_marks != null && (
                  <li><strong>practical_marks</strong> (optional) — Numeric practical marks.</li>
                )}
              </ul>
              <p className="pt-1">
                Download the pre-filled template below to get the latest student list and current marks for the selected class and subject. Update the marks and re-upload.
              </p>
            </div>
            <div className="flex items-center justify-end gap-2 pt-2 border-t border-border">
              <button
                type="button"
                onClick={() => setShowCsvInfoModal(false)}
                className="px-3 py-2 text-xs font-semibold border border-border rounded-lg hover:bg-muted"
              >
                Close
              </button>
              <button
                type="button"
                onClick={handleDownloadCsvTemplate}
                disabled={!marksGrid?.rows?.length}
                className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg disabled:opacity-50"
              >
                <Download className="w-3.5 h-3.5" />
                Download Template CSV
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
