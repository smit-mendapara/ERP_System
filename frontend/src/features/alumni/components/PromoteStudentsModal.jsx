import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { alumniApi } from '../api/alumniApi'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
export default function PromoteStudentsModal({ isOpen, onClose, onSuccess, batches = [] }) {
  const [selectedBatchId, setSelectedBatchId] = useState('')
  const [selectedStudentIds, setSelectedStudentIds] = useState([])
  const [search, setSearch] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [resultSummary, setResultSummary] = useState(null)

  const { data: eligibleStudents = [], isLoading } = useQuery({
    queryKey: ['eligible-students-for-promotion', search],
    queryFn: () => alumniApi.getEligibleStudents({ search: search || undefined }),
    enabled: isOpen && !resultSummary,
  })

  if (!isOpen) return null

  const handleSelectAll = (e) => {
    if (e.target.checked) {
      setSelectedStudentIds(eligibleStudents.map((s) => s.id))
    } else {
      setSelectedStudentIds([])
    }
  }

  const handleToggleStudent = (id) => {
    setSelectedStudentIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    )
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorMsg('')
    if (!selectedBatchId) {
      setErrorMsg('Please select a passing-out batch.')
      return
    }
    if (selectedStudentIds.length === 0) {
      setErrorMsg('Please select at least one student to promote.')
      return
    }

    try {
      setIsSubmitting(true)
      const res = await alumniApi.bulkPromoteStudents({
        batch_id: selectedBatchId,
        student_ids: selectedStudentIds,
      })
      setResultSummary(res)
      if (onSuccess) onSuccess()
    } catch (err) {
      setErrorMsg(err.response?.data?.error || err.response?.data?.detail || err.message || 'Promotion failed.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleClose = () => {
    setSelectedBatchId('')
    setSelectedStudentIds([])
    setResultSummary(null)
    setErrorMsg('')
    onClose()
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs overflow-y-auto">
      <div className="bg-background rounded-2xl shadow-2xl max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden border border-border">
        {/* Header */}
        <div className="px-6 py-4 border-b border-border flex items-center justify-between bg-muted/50">
          <div>
            <h3 className="text-lg font-bold text-foreground">Promote Students to Alumni</h3>
            <p className="text-xs text-muted-foreground mt-0.5">
              Only students who have formally left the school (<span className="font-semibold text-amber-700">status: Left</span>) can be promoted.
            </p>
          </div>
          <button
            type="button"
            onClick={handleClose}
            className="text-muted-foreground hover:text-muted-foreground p-1.5 rounded-lg hover:bg-muted/50 transition"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Body */}
        <div className="p-6 overflow-y-auto space-y-5">
          {errorMsg && (
            <div className="p-3 bg-destructive/10 border border-destructive/30 text-destructive text-sm rounded-xl">
              {errorMsg}
            </div>
          )}

          {resultSummary ? (
            <div className="space-y-4">
              <div className="p-4 bg-primary/10 border border-primary/30 rounded-xl">
                <h4 className="font-bold text-emerald-900 text-base">Promotion Process Completed</h4>
                <div className="flex gap-4 mt-2 text-sm text-primary">
                  <div>Total Processed: <span className="font-semibold">{resultSummary.total}</span></div>
                  <div>Successfully Promoted: <span className="font-semibold text-primary">{resultSummary.promoted_count}</span></div>
                  {resultSummary.failed_count > 0 && (
                    <div>Failed: <span className="font-semibold text-rose-600">{resultSummary.failed_count}</span></div>
                  )}
                </div>
              </div>

              <div className="border border-border rounded-xl overflow-hidden">
                <table className="min-w-full divide-y divide-slate-200 text-sm">
                  <thead className="bg-muted/50 text-foreground">
                    <tr>
                      <th className="px-4 py-2.5 text-left font-semibold">Student</th>
                      <th className="px-4 py-2.5 text-left font-semibold">Admission No</th>
                      <th className="px-4 py-2.5 text-left font-semibold">Status</th>
                      <th className="px-4 py-2.5 text-left font-semibold">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {resultSummary.results.map((r) => (
                      <tr key={r.student_id}>
                        <td className="px-4 py-2.5 font-medium text-foreground">{r.student_name}</td>
                        <td className="px-4 py-2.5 text-muted-foreground font-mono text-xs">{r.admission_number}</td>
                        <td className="px-4 py-2.5">
                          <Badge variant={r.status === 'SUCCESS' ? 'success' : 'danger'}>
                            {r.status}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5 text-muted-foreground text-xs">{r.error || 'Registered as alumni'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="flex justify-end pt-2">
                <button
                  type="button"
                  onClick={handleClose}
                  className="px-5 py-2.5 bg-primary text-white font-semibold text-sm rounded-xl hover:bg-primary/90 shadow-xs transition"
                >
                  Done
                </button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-foreground uppercase tracking-wider mb-1.5">
                  Target Passing-Out Batch *
                </label>
                <AppSelect
                  value={selectedBatchId}
                  onChange={(e) => setSelectedBatchId(e.target.value)}
                  className="w-full rounded-xl border-border shadow-xs text-sm focus:border-primary focus:ring-ring"
                  required
                >
                  <option value="">Select Passing-Out Cohort...</option>
                  {batches.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name} ({b.graduating_academic_year_name || 'Year N/A'})
                    </option>
                  ))}
                </AppSelect>
              </div>

              <div className="pt-2">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                  <label className="block text-xs font-bold text-foreground uppercase tracking-wider">
                    Eligible Left Students ({eligibleStudents.length})
                  </label>
                  <input
                    type="text"
                    placeholder="Filter by name or admission no..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    className="w-full sm:w-64 rounded-xl border-border shadow-xs text-xs focus:border-primary focus:ring-ring"
                  />
                </div>

                <div className="border border-border rounded-xl overflow-hidden max-h-64 overflow-y-auto">
                  {isLoading ? (
                    <div className="p-8 text-center text-muted-foreground text-sm">Loading eligible students...</div>
                  ) : eligibleStudents.length === 0 ? (
                    <div className="p-8 text-center text-muted-foreground text-sm">
                      No eligible Left students found awaiting promotion.
                    </div>
                  ) : (
                    <table className="min-w-full divide-y divide-slate-200 text-sm">
                      <thead className="bg-muted/50 sticky top-0 z-10 text-foreground">
                        <tr>
                          <th className="px-4 py-2.5 text-left w-10">
                            <input
                              type="checkbox"
                              checked={
                                eligibleStudents.length > 0 &&
                                selectedStudentIds.length === eligibleStudents.length
                              }
                              onChange={handleSelectAll}
                              className="rounded border-border text-primary focus:ring-ring"
                            />
                          </th>
                          <th className="px-4 py-2.5 text-left font-semibold">Student Name</th>
                          <th className="px-4 py-2.5 text-left font-semibold">Admission No</th>
                          <th className="px-4 py-2.5 text-left font-semibold">Last Class</th>
                          <th className="px-4 py-2.5 text-left font-semibold">Academic Year</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 bg-background">
                        {eligibleStudents.map((s) => (
                          <tr
                            key={s.id}
                            onClick={() => handleToggleStudent(s.id)}
                            className="hover:bg-muted/50 cursor-pointer transition"
                          >
                            <td className="px-4 py-2.5" onClick={(e) => e.stopPropagation()}>
                              <input
                                type="checkbox"
                                checked={selectedStudentIds.includes(s.id)}
                                onChange={() => handleToggleStudent(s.id)}
                                className="rounded border-border text-primary focus:ring-ring"
                              />
                            </td>
                            <td className="px-4 py-2.5 font-medium text-foreground">{s.full_name}</td>
                            <td className="px-4 py-2.5 text-muted-foreground font-mono text-xs">{s.admission_number}</td>
                            <td className="px-4 py-2.5 text-muted-foreground">
                              {s.last_enrolment_class} ({s.last_enrolment_section})
                            </td>
                            <td className="px-4 py-2.5 text-muted-foreground text-xs">{s.last_enrolment_year}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </div>

              {/* Footer */}
              <div className="pt-4 border-t border-border flex items-center justify-between">
                <div className="text-xs text-muted-foreground">
                  Selected <span className="font-bold text-primary">{selectedStudentIds.length}</span> students
                </div>
                <div className="flex space-x-2">
                  <button
                    type="button"
                    onClick={handleClose}
                    className="px-4 py-2 border border-border text-foreground font-medium text-sm rounded-xl hover:bg-muted/50 transition"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={isSubmitting || selectedStudentIds.length === 0}
                    className="px-5 py-2 bg-primary text-white font-semibold text-sm rounded-xl hover:bg-primary/90 shadow-xs transition disabled:opacity-50"
                  >
                    {isSubmitting ? 'Promoting...' : `Promote Selected (${selectedStudentIds.length})`}
                  </button>
                </div>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
