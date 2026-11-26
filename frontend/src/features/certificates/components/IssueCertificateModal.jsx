import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import { api } from '../../../services/api'

import AppSelect from '@/components/ui/AppSelect'
export default function IssueCertificateModal({ isOpen, onClose }) {
  const queryClient = useQueryClient()
  const [selectedStudent, setSelectedStudent] = useState(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedTypeCode, setSelectedTypeCode] = useState('')
  const [customInputs, setCustomInputs] = useState({})
  const [tcConfirmationOpen, setTcConfirmationOpen] = useState(false)
  const [feedback, setFeedback] = useState({ error: '', success: '' })

  const { data: types = [] } = useQuery({
    queryKey: ['certificate-types'],
    queryFn: () => certificatesApi.getCertificateTypes(),
    enabled: isOpen,
  })

  // Search students
  const { data: studentsData = [] } = useQuery({
    queryKey: ['students-search', searchQuery],
    queryFn: async () => {
      const res = await api.get('/students/', { params: { search: searchQuery } })
      return res.data.results || res.data
    },
    enabled: isOpen && searchQuery.trim().length >= 2,
  })

  useEffect(() => {
    if (types.length > 0 && !selectedTypeCode) {
      setSelectedTypeCode(types[0].code)
    }
  }, [types, selectedTypeCode])

  const currentType = types.find((t) => t.code === selectedTypeCode)

  const issueMutation = useMutation({
    mutationFn: (data) => certificatesApi.issueCertificate(data),
    onSuccess: () => {
      queryClient.invalidateQueries(['certificates-register'])
      queryClient.invalidateQueries(['students'])
      setTcConfirmationOpen(false)
      onClose()
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || err.response?.data?.error || 'Failed to issue certificate.', success: '' })
      setTcConfirmationOpen(false)
    },
  })

  const handleFormSubmit = (e) => {
    e.preventDefault()
    if (!selectedStudent) {
      setFeedback({ error: 'Please select a student.', success: '' })
      return
    }

    // Check if this type triggers student left side-effect
    if (currentType?.status_side_effect === 'STUDENT_LEFT') {
      setTcConfirmationOpen(true)
    } else {
      executeIssue()
    }
  }

  const executeIssue = () => {
    issueMutation.mutate({
      student_id: selectedStudent.id,
      certificate_type_code: selectedTypeCode,
      custom_inputs: customInputs,
    })
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
      <div className="bg-background rounded-2xl max-w-xl w-full p-6 shadow-xl border border-border max-h-[90vh] overflow-y-auto custom-scrollbar">
        <div className="flex items-center justify-between mb-4 border-b border-border pb-3">
          <div>
            <h3 className="text-lg font-bold text-foreground">Direct Issue Certificate</h3>
            <p className="text-xs text-muted-foreground">Issue an official attested certificate to an enrolled student.</p>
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

        <form onSubmit={handleFormSubmit} className="space-y-4">
          {/* Certificate Type Selection */}
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">Certificate Type</label>
            <AppSelect
              value={selectedTypeCode}
              onChange={(e) => {
                setSelectedTypeCode(e.target.value)
                setCustomInputs({})
              }}
              className="w-full px-3 py-2 text-sm border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
            >
              {types.map((t) => (
                <option key={t.id} value={t.code}>
                  {t.display_name} ({t.code})
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Student Search & Selection */}
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">Select Student</label>
            {selectedStudent ? (
              <div className="flex items-center justify-between p-3 bg-primary/10/60 border border-primary/30 rounded-xl">
                <div>
                  <div className="text-sm font-bold text-primary">
                    {selectedStudent.first_name} {selectedStudent.last_name}
                  </div>
                  <div className="text-xs text-primary">
                    Admission No: {selectedStudent.admission_number} | Status: {selectedStudent.status}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedStudent(null)}
                  className="text-xs font-semibold text-primary hover:underline"
                >
                  Change
                </button>
              </div>
            ) : (
              <div>
                <input
                  type="text"
                  placeholder="Search by student name or admission number..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
                />
                {searchQuery.length >= 2 && (
                  <div className="mt-1 border border-border rounded-xl max-h-40 overflow-y-auto divide-y divide-slate-100 bg-background shadow-xs">
                    {studentsData.length === 0 ? (
                      <div className="p-3 text-xs text-muted-foreground text-center">No students found.</div>
                    ) : (
                      studentsData.map((stu) => (
                        <button
                          key={stu.id}
                          type="button"
                          onClick={() => {
                            setSelectedStudent(stu)
                            setSearchQuery('')
                          }}
                          className="w-full text-left p-2.5 hover:bg-muted/50 transition text-xs flex justify-between items-center"
                        >
                          <span className="font-semibold text-foreground">
                            {stu.first_name} {stu.last_name}
                          </span>
                          <span className="text-muted-foreground">{stu.admission_number}</span>
                        </button>
                      ))
                    )}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Dynamic Required Inputs */}
          {currentType?.requires_inputs?.length > 0 && (
            <div className="p-4 bg-muted/50 rounded-xl border border-border space-y-3">
              <span className="text-xs font-bold text-foreground block">Required Details for {currentType.display_name}</span>
              {currentType.requires_inputs.map((reqKey) => {
                const label = reqKey.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
                const isDateField = reqKey.includes('date')
                return (
                  <div key={reqKey}>
                    <label className="block text-xs font-semibold text-foreground mb-1">{label}</label>
                    <input
                      type={isDateField ? 'date' : 'text'}
                      value={customInputs[reqKey] || ''}
                      onChange={(e) => setCustomInputs({ ...customInputs, [reqKey]: e.target.value })}
                      placeholder={`Enter ${label.toLowerCase()}...`}
                      className="w-full px-3 py-2 text-sm border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
                      required
                    />
                  </div>
                )
              })}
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
              disabled={issueMutation.isLoading}
              className="px-5 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl transition"
            >
              {issueMutation.isLoading ? 'Issuing...' : 'Issue Certificate'}
            </button>
          </div>
        </form>

        {/* TC Side Effect Confirmation Dialog */}
        {tcConfirmationOpen && (
          <div className="fixed inset-0 z-60 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
            <div className="bg-background rounded-2xl max-w-md w-full p-6 shadow-2xl border border-border">
              <div className="h-12 w-12 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center mx-auto mb-3">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <h4 className="text-lg font-bold text-foreground text-center mb-1">
                Confirm Transfer Certificate Issuance
              </h4>
              <p className="text-xs text-muted-foreground text-center mb-4 leading-relaxed">
                Issuing a Transfer Certificate will officially mark student{' '}
                <strong>{selectedStudent?.first_name} {selectedStudent?.last_name}</strong> as{' '}
                <span className="font-bold text-amber-700">LEFT</span> in institutional records.
                This action is permanent and logged in the audit trail.
              </p>
              <div className="flex items-center justify-end space-x-3 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => setTcConfirmationOpen(false)}
                  className="px-4 py-2 text-sm font-semibold text-muted-foreground hover:text-foreground"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={executeIssue}
                  disabled={issueMutation.isLoading}
                  className="px-4 py-2 text-sm font-semibold text-white bg-amber-600 hover:bg-amber-700 rounded-xl transition"
                >
                  {issueMutation.isLoading ? 'Processing...' : 'Confirm & Issue TC'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
