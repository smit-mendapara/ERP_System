import { useState, useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import examsApi from '../api/examsApi'
import showToast from '@/utils/toast'

export default function MarksMatrixGrid({ examId, classId, sectionId = '', isTeacher = false }) {
  const qc = useQueryClient()
  const [draft, setDraft] = useState({})
  const [dirtyKeys, setDirtyKeys] = useState({})
  const [onlyEditable, setOnlyEditable] = useState(isTeacher)
  const inputRefs = useRef({})

  const { data: matrix, isLoading } = useQuery({
    queryKey: ['marks-matrix', examId, classId, sectionId],
    queryFn: () => examsApi.getMarksMatrix(examId, classId, sectionId ? { section_id: sectionId } : {}),
    enabled: Boolean(examId && classId),
  })

  useEffect(() => {
    if (!matrix?.rows) return
    const next = {}
    matrix.rows.forEach((r) => {
      Object.entries(r.marks || {}).forEach(([subId, cell]) => {
        next[`${r.student_id}::${subId}`] = {
          theory_marks_obtained: cell.theory_marks_obtained ?? '',
          practical_marks_obtained: cell.practical_marks_obtained ?? '',
          is_absent: Boolean(cell.is_absent),
          editable: Boolean(cell.editable),
        }
      })
    })
    setDraft(next)
    setDirtyKeys({})
  }, [matrix])

  const saveMut = useMutation({
    mutationFn: () => {
      const entries = Object.keys(dirtyKeys).map((key) => {
        const [student_id, subject_id] = key.split('::')
        const cell = draft[key] || {}
        return {
          student_id,
          subject_id,
          is_absent: Boolean(cell.is_absent),
          theory_marks_obtained: cell.is_absent || cell.theory_marks_obtained === '' ? null : Number(cell.theory_marks_obtained),
          practical_marks_obtained:
            cell.is_absent || cell.practical_marks_obtained === '' ? null : Number(cell.practical_marks_obtained),
        }
      })
      return examsApi.saveMarksMatrix(examId, classId, entries)
    },
    onSuccess: (res) => {
      qc.invalidateQueries(['marks-matrix', examId, classId])
      qc.invalidateQueries(['marks-grid'])
      qc.invalidateQueries(['teacher-exams'])
      setDirtyKeys({})
      showToast.success(`Saved ${res.saved_count} mark(s).`)
    },
    onError: (err) => {
      const msg = err?.response?.data?.detail || 'Failed to save marks.'
      showToast.error(typeof msg === 'string' ? msg : JSON.stringify(msg))
    },
  })

  const updateCell = (studentId, subjectId, patch) => {
    const key = `${studentId}::${subjectId}`
    setDraft((prev) => ({
      ...prev,
      [key]: { ...(prev[key] || {}), ...patch },
    }))
    setDirtyKeys((prev) => ({ ...prev, [key]: true }))
  }

  const toggleAbsent = (studentId, subjectId) => {
    const key = `${studentId}::${subjectId}`
    const curr = draft[key]
    if (!curr?.editable) return
    const nextAbsent = !curr.is_absent
    updateCell(studentId, subjectId, {
      is_absent: nextAbsent,
      ...(nextAbsent ? { theory_marks_obtained: '', practical_marks_obtained: '' } : {}),
    })
  }

  const handleKeyNav = (e, rowIdx, colKey) => {
    if (!['Enter', 'ArrowDown', 'ArrowUp'].includes(e.key)) return
    e.preventDefault()
    const delta = e.key === 'ArrowUp' ? -1 : 1
    const nextRef = inputRefs.current[`${rowIdx + delta}::${colKey}`]
    if (nextRef) nextRef.focus()
  }

  if (isLoading) {
    return <div className="p-6 text-xs text-muted-foreground">Loading marks matrix...</div>
  }
  if (!matrix?.schedules?.length) {
    return <div className="p-6 text-xs text-muted-foreground">No subjects scheduled for this class yet.</div>
  }

  const rows = matrix.rows || []
  const hasAnyEditable = rows.some((r) => Object.values(r.marks || {}).some((m) => m.editable))
  const lockedStatuses = Array.from(new Set(rows.map((r) => r.section_status).filter((st) => st && st !== 'IN_PROGRESS')))
  const schedules = (matrix.schedules || []).filter((sch) => {
    if (!onlyEditable || !hasAnyEditable) return true
    return rows.some((r) => r.marks?.[sch.subject_id]?.editable)
  })
  const dirtyCount = Object.keys(dirtyKeys).length

  return (
    <div className="space-y-3">
      {isTeacher && !hasAnyEditable && lockedStatuses.length > 0 && (
        <div className="p-3 rounded-xl border border-amber-200 bg-amber-50 text-xs text-amber-800">
          {lockedStatuses.includes('PUBLISHED')
            ? 'This section is PUBLISHED. Marks are locked and read-only.'
            : 'This section is marked Done (READY). Click "Revert Done" in the Class Teacher panel above to edit marks.'}
        </div>
      )}
      <div className="flex flex-wrap items-center justify-between gap-2 bg-background p-3 rounded-xl border border-border">
        <div className="flex items-center gap-3 text-xs text-muted-foreground">
          <span>Tip: <strong>Double-click</strong> a cell or type <code className="px-1 bg-muted rounded">AB</code> to mark absent. Use <strong>Enter / ↑ / ↓</strong> to move vertically.</span>
          {isTeacher && (
            <label className="inline-flex items-center gap-1.5 text-foreground font-medium cursor-pointer ml-2">
              <input
                type="checkbox"
                checked={onlyEditable}
                onChange={(e) => setOnlyEditable(e.target.checked)}
                className="rounded border-border"
              />
              Show only my subjects
            </label>
          )}
        </div>
        <button
          type="button"
          disabled={dirtyCount === 0 || saveMut.isPending}
          onClick={() => saveMut.mutate()}
          className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg disabled:opacity-50"
        >
          {saveMut.isPending ? 'Saving...' : `Save Changes (${dirtyCount})`}
        </button>
      </div>

      <div className="bg-background rounded-2xl border border-border overflow-auto max-h-[65vh]">
        <table className="w-full text-left text-xs border-collapse">
          <thead className="bg-muted/80 border-b border-border text-muted-foreground uppercase sticky top-0 z-20">
            <tr>
              <th className="py-2.5 px-3 sticky left-0 bg-muted z-30 border-r border-border min-w-[90px]">Adm No</th>
              <th className="py-2.5 px-3 sticky left-[90px] bg-muted z-30 border-r border-border min-w-[160px]">Student</th>
              <th className="py-2.5 px-3 border-r border-border">Sec</th>
              {schedules.map((sch) => (
                <th key={sch.subject_id} className="py-2 px-3 border-r border-border text-center min-w-[130px]">
                  <div className="font-bold text-foreground">{sch.subject_name}</div>
                  <div className="text-[10px] font-normal text-muted-foreground">
                    Th /{sch.theory_max_marks}
                    {sch.practical_max_marks != null ? ` • Pr /${sch.practical_max_marks}` : ''}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border/60">
            {rows.map((r, rowIdx) => (
              <tr key={r.student_id} className="hover:bg-muted/20">
                <td className="py-2 px-3 font-mono sticky left-0 bg-background z-10 border-r border-border">{r.admission_number}</td>
                <td className="py-2 px-3 font-medium sticky left-[90px] bg-background z-10 border-r border-border">{r.student_name}</td>
                <td className="py-2 px-3 border-r border-border whitespace-nowrap">{r.section_name}</td>
                {schedules.map((sch) => {
                  const key = `${r.student_id}::${sch.subject_id}`
                  const serverCell = r.marks?.[sch.subject_id]
                  const cell = draft[key] || {
                    theory_marks_obtained: serverCell?.theory_marks_obtained ?? '',
                    practical_marks_obtained: serverCell?.practical_marks_obtained ?? '',
                    is_absent: Boolean(serverCell?.is_absent),
                    editable: Boolean(serverCell?.editable),
                  }
                  const isDirty = Boolean(dirtyKeys[key])
                  const thInvalid =
                    !cell.is_absent &&
                    cell.theory_marks_obtained !== '' &&
                    Number(cell.theory_marks_obtained) > sch.theory_max_marks
                  const prInvalid =
                    !cell.is_absent &&
                    sch.practical_max_marks != null &&
                    cell.practical_marks_obtained !== '' &&
                    Number(cell.practical_marks_obtained) > sch.practical_max_marks

                  return (
                    <td
                      key={sch.subject_id}
                      onDoubleClick={() => toggleAbsent(r.student_id, sch.subject_id)}
                      title={cell.editable ? 'Double-click or type AB to toggle absent' : 'Read-only (not assigned or locked)'}
                      className={`p-1.5 border-r border-border text-center select-none ${
                        !cell.editable ? 'bg-muted/40 opacity-70' : isDirty ? 'bg-amber-50/70' : ''
                      }`}
                    >
                      {cell.is_absent ? (
                        <button
                          type="button"
                          disabled={!cell.editable}
                          onClick={() => toggleAbsent(r.student_id, sch.subject_id)}
                          className="w-full py-1 px-2 text-[11px] font-bold rounded bg-rose-100 text-rose-700 border border-rose-300 disabled:cursor-not-allowed"
                        >
                          AB
                        </button>
                      ) : (
                        <div className="flex items-center justify-center gap-1">
                          <input
                            ref={(el) => { inputRefs.current[`${rowIdx}::${sch.subject_id}::th`] = el }}
                            type="text"
                            inputMode="decimal"
                            disabled={!cell.editable}
                            value={cell.theory_marks_obtained}
                            onKeyDown={(e) => handleKeyNav(e, rowIdx, `${sch.subject_id}::th`)}
                            onChange={(e) => {
                              const val = e.target.value.trim()
                              if (val.toUpperCase() === 'AB' || val.toUpperCase() === 'A') {
                                updateCell(r.student_id, sch.subject_id, {
                                  is_absent: true,
                                  theory_marks_obtained: '',
                                  practical_marks_obtained: '',
                                })
                                return
                              }
                              updateCell(r.student_id, sch.subject_id, { theory_marks_obtained: val })
                            }}
                            placeholder="Th"
                            className={`w-14 px-1.5 py-1 text-center text-xs border rounded ${
                              thInvalid ? 'border-rose-500 bg-rose-50' : 'border-border'
                            } disabled:bg-muted/60`}
                          />
                          {sch.practical_max_marks != null && (
                            <input
                              ref={(el) => { inputRefs.current[`${rowIdx}::${sch.subject_id}::pr`] = el }}
                              type="text"
                              inputMode="decimal"
                              disabled={!cell.editable}
                              value={cell.practical_marks_obtained}
                              onKeyDown={(e) => handleKeyNav(e, rowIdx, `${sch.subject_id}::pr`)}
                              onChange={(e) => {
                                const val = e.target.value.trim()
                                if (val.toUpperCase() === 'AB' || val.toUpperCase() === 'A') {
                                  updateCell(r.student_id, sch.subject_id, {
                                    is_absent: true,
                                    theory_marks_obtained: '',
                                    practical_marks_obtained: '',
                                  })
                                  return
                                }
                                updateCell(r.student_id, sch.subject_id, { practical_marks_obtained: val })
                              }}
                              placeholder="Pr"
                              className={`w-12 px-1.5 py-1 text-center text-xs border rounded ${
                                prInvalid ? 'border-rose-500 bg-rose-50' : 'border-border'
                              } disabled:bg-muted/60`}
                            />
                          )}
                        </div>
                      )}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
