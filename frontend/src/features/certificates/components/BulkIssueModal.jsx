import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import { api } from '../../../services/api'

import AppSelect from '@/components/ui/AppSelect'
export default function BulkIssueModal({ isOpen, onClose }) {
  const queryClient = useQueryClient()
  const [selectedTypeCode, setSelectedTypeCode] = useState('')
  const [selectedClassId, setSelectedClassId] = useState('')
  const [selectedStudents, setSelectedStudents] = useState([])
  const [customInputs, setCustomInputs] = useState({})
  const [bulkResult, setBulkResult] = useState(null)
  const [feedback, setFeedback] = useState({ error: '', success: '' })

  const { data: types = [] } = useQuery({
    queryKey: ['certificate-types'],
    queryFn: () => certificatesApi.getCertificateTypes(),
    enabled: isOpen,
  })

  // Filter out types that prohibit bulk issue (like TC)
  const eligibleTypes = types.filter((t) => t.allow_bulk_issue)

  const { data: classes = [] } = useQuery({
    queryKey: ['academic-classes'],
    queryFn: async () => {
      const res = await api.get('/academics/academic-classes/')
      return res.data.results || res.data
    },
    enabled: isOpen,
  })

  const { data: students = [], isLoading: loadingStudents } = useQuery({
    queryKey: ['students-by-class', selectedClassId],
    queryFn: async () => {
      const res = await api.get('/students/', { params: { class_id: selectedClassId, status: 'ACTIVE' } })
      return res.data.results || res.data
    },
    enabled: isOpen && Boolean(selectedClassId),
  })

  const currentType = eligibleTypes.find((t) => t.code === selectedTypeCode) || eligibleTypes[0]

  const bulkMutation = useMutation({
    mutationFn: (data) => certificatesApi.bulkIssueCertificates(data),
    onSuccess: (data) => {
      setBulkResult(data)
      queryClient.invalidateQueries(['certificates-register'])
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || err.response?.data?.error || 'Bulk issuance failed.', success: '' })
    },
  })

  const toggleSelectAll = () => {
    if (selectedStudents.length === students.length) {
      setSelectedStudents([])
    } else {
      setSelectedStudents(students.map((s) => s.id))
    }
  }

  const toggleStudent = (id) => {
    setSelectedStudents((prev) =>
      prev.includes(id) ? prev.filter((sId) => sId !== id) : [...prev, id]
    )
  }

  const handleExecute = (e) => {
    e.preventDefault()
    if (selectedStudents.length === 0) {
      setFeedback({ error: 'Please select at least one student.', success: '' })
      return
    }

    const customByStudent = {}
    selectedStudents.forEach((id) => {
      customByStudent[id] = customInputs
    })

    bulkMutation.mutate({
      certificate_type_code: currentType.code,
      student_ids: selectedStudents,
      custom_inputs_by_student: customByStudent,
    })
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
      <div className="bg-background rounded-2xl max-w-2xl w-full p-6 shadow-xl border border-border max-h-[90vh] overflow-y-auto custom-scrollbar">
        <div className="flex items-center justify-between mb-4 border-b border-border pb-3">
          <div>
            <h3 className="text-lg font-bold text-foreground">Bulk Certificate Issuance</h3>
            <p className="text-xs text-muted-foreground">Issue certificates in batches for an entire class or cohort.</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-muted-foreground hover:text-muted-foreground p-1"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {feedback.error && (
          <div className="p-3 mb-4 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-xl">
            {feedback.error}
          </div>
        )}

        {bulkResult ? (
          <div className="space-y-4">
            <div className="p-4 bg-primary/10 border border-primary/30 rounded-xl text-center">
              <h4 className="text-base font-bold text-emerald-900">Bulk Issuance Complete</h4>
              <p className="text-xs text-primary mt-1">
                Successfully issued {bulkResult.issued_count} of {bulkResult.total} certificate(s).
                {bulkResult.failed_count > 0 && ` (${bulkResult.failed_count} failed)`}
              </p>
            </div>

            <div className="max-h-60 overflow-y-auto divide-y divide-slate-100 border border-border rounded-xl">
              {bulkResult.results.map((res) => (
                <div key={res.student_id} className="p-3 text-xs flex justify-between items-center">
                  <span className="font-semibold text-foreground">{res.student_name}</span>
                  {res.status === 'SUCCESS' ? (
                    <span className="font-mono text-primary bg-primary/10 px-2 py-0.5 rounded">
                      {res.certificate_number}
                    </span>
                  ) : (
                    <span className="text-rose-600">{res.error}</span>
                  )}
                </div>
              ))}
            </div>

            <div className="flex justify-end pt-3">
              <button
                type="button"
                onClick={onClose}
                className="px-5 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl transition"
              >
                Done
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleExecute} className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">Certificate Type</label>
                <AppSelect
                  value={selectedTypeCode || currentType?.code || ''}
                  onChange={(e) => setSelectedTypeCode(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
                >
                  {eligibleTypes.map((t) => (
                    <option key={t.id} value={t.code}>
                      {t.display_name} ({t.code})
                    </option>
                  ))}
                </AppSelect>
              </div>

              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">Target Academic Class</label>
                <AppSelect
                  value={selectedClassId}
                  onChange={(e) => {
                    setSelectedClassId(e.target.value)
                    setSelectedStudents([])
                  }}
                  className="w-full px-3 py-2 text-sm border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
                  required
                >
                  <option value="">Select Class...</option>
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name || c.class_grade?.name || 'Class'}
                    </option>
                  ))}
                </AppSelect>
              </div>
            </div>

            {/* Custom Inputs required for this type */}
            {currentType?.requires_inputs?.length > 0 && (
              <div className="p-3 bg-muted/50 rounded-xl border border-border space-y-2">
                <span className="text-xs font-bold text-foreground block">Common Inputs for Cohort</span>
                {currentType.requires_inputs.map((inp) => (
                  <div key={inp}>
                    <label className="block text-xs font-semibold text-foreground mb-1">
                      {inp.replace(/_/g, ' ').toUpperCase()}
                    </label>
                    <input
                      type="text"
                      value={customInputs[inp] || ''}
                      onChange={(e) => setCustomInputs({ ...customInputs, [inp]: e.target.value })}
                      placeholder={`Enter default ${inp}...`}
                      className="w-full px-3 py-2 text-sm border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
                      required
                    />
                  </div>
                ))}
              </div>
            )}

            {/* Student Checklist */}
            {selectedClassId && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-xs font-semibold text-foreground">
                    Select Students ({selectedStudents.length} selected)
                  </label>
                  <button
                    type="button"
                    onClick={toggleSelectAll}
                    className="text-xs font-semibold text-primary hover:underline"
                  >
                    {selectedStudents.length === students.length ? 'Deselect All' : 'Select All'}
                  </button>
                </div>

                {loadingStudents ? (
                  <div className="py-6 text-center text-xs text-muted-foreground">Loading students...</div>
                ) : (
                  <div className="max-h-52 overflow-y-auto border border-border rounded-xl divide-y divide-slate-100 custom-scrollbar">
                    {students.map((stu) => (
                      <label
                        key={stu.id}
                        className="flex items-center p-2.5 hover:bg-muted/50 transition cursor-pointer text-xs"
                      >
                        <input
                          type="checkbox"
                          checked={selectedStudents.includes(stu.id)}
                          onChange={() => toggleStudent(stu.id)}
                          className="rounded border-border text-primary focus:ring-ring mr-3"
                        />
                        <span className="font-semibold text-foreground flex-1">
                          {stu.first_name} {stu.last_name}
                        </span>
                        <span className="text-muted-foreground font-mono">{stu.admission_number}</span>
                      </label>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="flex items-center justify-end space-x-3 pt-4 border-t border-border">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 text-sm font-semibold text-muted-foreground hover:text-foreground"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={bulkMutation.isLoading || selectedStudents.length === 0}
                className="px-5 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl transition"
              >
                {bulkMutation.isLoading ? 'Generating Batch...' : `Issue to ${selectedStudents.length} Student(s)`}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}
