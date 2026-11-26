import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import examsApi from '../api/examsApi'
import PaginationBar from '../components/PaginationBar'

import AppSelect from '@/components/ui/AppSelect'
export default function TeacherExamsPage() {
  const qc = useQueryClient()
  const [selectedExamId, setSelectedExamId] = useState('')
  const [selectedSubjectKey, setSelectedSubjectKey] = useState('')
  const [marksDraft, setMarksDraft] = useState({})
  const [marksPage, setMarksPage] = useState(1)
  const [resultsPage, setResultsPage] = useState(1)
  const [feedback, setFeedback] = useState('')
  const [errorMsg, setErrorMsg] = useState('')
  const [csvErrors, setCsvErrors] = useState([])

  const { data: exams = [], isLoading } = useQuery({
    queryKey: ['teacher-exams'],
    queryFn: examsApi.getTeacherExams,
  })

  const currentExam = exams.find((e) => e.id === selectedExamId) || exams[0]
  const activeExamId = currentExam?.id || ''

  const [classId, subjectId] = selectedSubjectKey ? selectedSubjectKey.split(':') : ['', '']

  const { data: marksGrid, refetch: refetchGrid } = useQuery({
    queryKey: ['teacher-marks-grid', activeExamId, classId, subjectId],
    queryFn: () => examsApi.getTeacherMarksGrid(activeExamId, classId, subjectId),
    enabled: Boolean(activeExamId && classId && subjectId),
  })

  const { data: classResults } = useQuery({
    queryKey: ['teacher-class-results', activeExamId, classId],
    queryFn: () => examsApi.getTeacherClassResults(activeExamId, classId),
    enabled: Boolean(activeExamId && classId),
  })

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

  const notify = (msg) => { setErrorMsg(''); setFeedback(msg) }
  const fail = (err) => {
    setFeedback('')
    setErrorMsg(err?.response?.data?.detail || JSON.stringify(err?.response?.data || err.message))
  }

  const saveMut = useMutation({
    mutationFn: () => {
      const rows = Object.entries(marksDraft).map(([student_id, val]) => ({
        student_id,
        is_absent: Boolean(val.is_absent),
        theory_marks_obtained: val.is_absent || val.theory_marks_obtained === '' ? null : Number(val.theory_marks_obtained),
        practical_marks_obtained: val.is_absent || val.practical_marks_obtained === '' ? null : Number(val.practical_marks_obtained),
      }))
      return examsApi.saveTeacherMarks(activeExamId, classId, subjectId, rows)
    },
    onSuccess: (d) => { refetchGrid(); notify(`Saved ${d.saved_count} mark(s).`) },
    onError: fail,
  })

  const handleCsvUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setCsvErrors([])
    try {
      const res = await examsApi.importTeacherMarksCsv(activeExamId, classId, subjectId, file)
      refetchGrid()
      notify(`Imported ${res.saved_count} mark(s).`)
    } catch (err) {
      if (err?.response?.data?.errors) setCsvErrors(err.response.data.errors)
      fail(err)
    } finally {
      e.target.value = ''
    }
  }

  if (isLoading) return <div className="p-6 text-xs text-muted-foreground">Loading assigned exams...</div>

  return (
    <div className="space-y-6">
      <div className="bg-background p-5 rounded-2xl border border-border flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-foreground">My Exams &amp; Marks Entry</h1>
          <p className="text-xs text-muted-foreground">Enter marks for your assigned subjects or class-teacher sections, and mark sections Done</p>
        </div>
        <AppSelect
          value={activeExamId}
          onChange={(e) => { setSelectedExamId(e.target.value); setSelectedSubjectKey('') }}
          className="px-3 py-2 text-xs border border-border rounded-lg bg-background font-semibold"
        >
          {exams.map((ex) => (
            <option key={ex.id} value={ex.id}>{ex.name} ({ex.academic_year_name})</option>
          ))}
        </AppSelect>
      </div>

      {feedback && <div className="p-3 rounded-xl bg-primary/10 border border-primary/30 text-xs text-primary font-medium">{feedback}</div>}
      {errorMsg && <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 font-medium">{errorMsg}</div>}

      {currentExam?.class_teacher_sections?.length > 0 && (
        <div className="bg-background p-5 rounded-2xl border border-border space-y-3">
          <h2 className="text-sm font-bold text-foreground">Class Teacher — Section Done Panel</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {currentExam.class_teacher_sections.map((sec) => (
              <div key={sec.section_id} className="p-4 rounded-xl border border-border flex items-center justify-between">
                <div>
                  <div className="text-xs font-bold text-foreground">{sec.class_name} — Section {sec.section_name}</div>
                  <div className="text-[11px] text-muted-foreground mt-0.5">Status: <span className="font-semibold text-primary">{sec.status}</span></div>
                </div>
                {sec.status === 'IN_PROGRESS' && (
                  <button
                    type="button"
                    onClick={async () => {
                      try { await examsApi.markSectionDone(activeExamId, sec.section_id); qc.invalidateQueries(['teacher-exams']); notify(`Section ${sec.section_name} marked Done.`) } catch (e) { fail(e) }
                    }}
                    className="px-3 py-1.5 text-xs font-semibold bg-primary text-white rounded-lg"
                  >
                    Mark Done
                  </button>
                )}
                {sec.status === 'READY' && (
                  <button
                    type="button"
                    onClick={async () => {
                      try { await examsApi.revertSectionDone(activeExamId, sec.section_id); qc.invalidateQueries(['teacher-exams']); notify(`Section ${sec.section_name} reverted to IN_PROGRESS.`) } catch (e) { fail(e) }
                    }}
                    className="px-3 py-1.5 text-xs font-semibold bg-amber-600 text-white rounded-lg"
                  >
                    Revert Done
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {currentExam && (
        <div className="bg-background p-5 rounded-2xl border border-border space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <AppSelect
              value={selectedSubjectKey}
              onChange={(e) => setSelectedSubjectKey(e.target.value)}
              className="px-3 py-2 text-xs border border-border rounded-lg font-semibold"
            >
              <option value="">Select Class &amp; Subject</option>
              {currentExam.subjects.map((s) => (
                <option key={`${s.class_id}:${s.subject_id}`} value={`${s.class_id}:${s.subject_id}`}>
                  {s.class_name} — {s.subject_name} ({s.subject_code}){s.is_class_teacher ? ' [Class Teacher]' : ''}
                </option>
              ))}
            </AppSelect>
            {classId && subjectId && (
              <>
                <label className="px-3 py-2 text-xs font-semibold bg-muted border border-border rounded-lg cursor-pointer">
                  Import CSV
                  <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
                </label>
                <button type="button" onClick={() => saveMut.mutate()} className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg ml-auto">
                  Save Marks
                </button>
              </>
            )}
          </div>

          {csvErrors.length > 0 && (
            <div className="bg-rose-50 border border-rose-200 p-3 rounded-xl text-xs text-rose-800 space-y-1">
              <p className="font-bold">CSV Errors:</p>
              {csvErrors.map((er, i) => <div key={i}>Row {er.row} ({er.admission_number}): {er.error}</div>)}
            </div>
          )}

          {marksGrid?.rows && (
            <table className="w-full text-left text-xs">
              <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
                <tr>
                  <th className="py-2 px-3">Adm No</th>
                  <th className="py-2 px-3">Student</th>
                  <th className="py-2 px-3">Section</th>
                  <th className="py-2 px-3">AB</th>
                  <th className="py-2 px-3">Theory (/{marksGrid.schedule.theory_max_marks})</th>
                  {marksGrid.schedule.practical_max_marks != null && (
                    <th className="py-2 px-3">Practical (/{marksGrid.schedule.practical_max_marks})</th>
                  )}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {marksGrid.rows.slice((marksPage - 1) * 20, marksPage * 20).map((r) => {
                  const d = marksDraft[r.student_id] || {}
                  return (
                    <tr key={r.student_id}>
                      <td className="py-2 px-3 font-mono">{r.admission_number}</td>
                      <td className="py-2 px-3 font-medium">{r.student_name}</td>
                      <td className="py-2 px-3">{r.section_name}</td>
                      <td className="py-2 px-3">
                        <input
                          type="checkbox"
                          checked={Boolean(d.is_absent)}
                          onChange={(e) => setMarksDraft({ ...marksDraft, [r.student_id]: { ...d, is_absent: e.target.checked, theory_marks_obtained: '', practical_marks_obtained: '' } })}
                        />
                      </td>
                      <td className="py-2 px-3">
                        <input
                          type="number"
                          disabled={Boolean(d.is_absent)}
                          value={d.theory_marks_obtained ?? ''}
                          onChange={(e) => setMarksDraft({ ...marksDraft, [r.student_id]: { ...d, theory_marks_obtained: e.target.value } })}
                          className="w-24 px-2 py-1 border rounded"
                        />
                      </td>
                      {marksGrid.schedule.practical_max_marks != null && (
                        <td className="py-2 px-3">
                          <input
                            type="number"
                            disabled={Boolean(d.is_absent)}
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
          )}
          {marksGrid?.rows && (
            <PaginationBar
              page={marksPage}
              totalPages={Math.ceil(marksGrid.rows.length / 20)}
              count={marksGrid.rows.length}
              hasPrev={marksPage > 1}
              hasNext={marksPage * 20 < marksGrid.rows.length}
              onPageChange={setMarksPage}
            />
          )}
        </div>
      )}

      {classResults?.rows?.length > 0 && (
        <div className="bg-background rounded-2xl border border-border overflow-hidden">
          <div className="px-4 py-3 border-b text-xs font-bold text-foreground">Published Class Results — {classResults.class_name}</div>
          <table className="w-full text-left text-xs">
            <thead className="bg-muted/50 border-b text-muted-foreground uppercase">
              <tr>
                <th className="py-2 px-4">Adm No</th>
                <th className="py-2 px-4">Student</th>
                <th className="py-2 px-4">Section</th>
                <th className="py-2 px-4">Percentage</th>
                <th className="py-2 px-4">Result</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {classResults.rows.slice((resultsPage - 1) * 20, resultsPage * 20).map((r) => (
                <tr key={r.student_id}>
                  <td className="py-2 px-4 font-mono">{r.admission_number}</td>
                  <td className="py-2 px-4 font-semibold">{r.student_name}</td>
                  <td className="py-2 px-4">{r.section_name}</td>
                  <td className="py-2 px-4">{r.percentage != null ? `${r.percentage}%` : '—'}</td>
                  <td className="py-2 px-4">{r.result || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <PaginationBar
            page={resultsPage}
            totalPages={Math.ceil(classResults.rows.length / 20)}
            count={classResults.rows.length}
            hasPrev={resultsPage > 1}
            hasNext={resultsPage * 20 < classResults.rows.length}
            onPageChange={setResultsPage}
          />
        </div>
      )}
    </div>
  )
}
