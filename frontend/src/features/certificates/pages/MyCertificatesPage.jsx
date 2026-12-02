import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import { useChild } from '../../auth/context/ChildContext'
import Badge from '@/components/ui/AppBadge'
import CertificateDetailModal from '../components/CertificateDetailModal'

import AppSelect from '@/components/ui/AppSelect'
export default function MyCertificatesPage() {
  const queryClient = useQueryClient()
  const { selectedChildId: globalChildId, setSelectedChildId: setGlobalChildId } = useChild()
  const [activeTab, setActiveTab] = useState('certificates')
  const [selectedStudentId, setSelectedStudentId] = useState(globalChildId || '')

  useEffect(() => {
    if (globalChildId && globalChildId !== selectedStudentId) {
      setSelectedStudentId(globalChildId)
    }
  }, [globalChildId])
  const [selectedCertId, setSelectedCertId] = useState(null)
  const [requestModalOpen, setRequestModalOpen] = useState(false)
  const [selectedTypeCode, setSelectedTypeCode] = useState('')
  const [inputValues, setInputValues] = useState({})
  const [feedback, setFeedback] = useState({ error: '', success: '' })

  // Accessible students (for self or parent's family)
  const { data: students = [] } = useQuery({
    queryKey: ['portal-my-students'],
    queryFn: certificatesApi.getMyStudents,
    onSuccess: (data) => {
      if (data.length > 0 && !selectedStudentId) {
        setSelectedStudentId(data[0].id)
      }
    },
  })

  // Types
  const { data: types = [] } = useQuery({
    queryKey: ['certificate-types'],
    queryFn: () => certificatesApi.getCertificateTypes({ is_active: true }),
  })

  useEffect(() => {
    if (types.length > 0 && !selectedTypeCode) {
      setSelectedTypeCode(types[0].code)
    }
  }, [types, selectedTypeCode])

  // Certificates for selected student
  const { data: certificates = [], isLoading: loadingCerts } = useQuery({
    queryKey: ['portal-my-certificates', selectedStudentId],
    queryFn: () => certificatesApi.getMyCertificates({ student_id: selectedStudentId || undefined }),
    enabled: Boolean(selectedStudentId) || students.length === 0,
  })

  // Requests for selected student
  const { data: requests = [], isLoading: loadingReqs } = useQuery({
    queryKey: ['portal-my-requests', selectedStudentId],
    queryFn: () => certificatesApi.getMyRequests({ student_id: selectedStudentId || undefined }),
    enabled: Boolean(selectedStudentId) || students.length === 0,
  })

  const submitRequestMutation = useMutation({
    mutationFn: (data) => certificatesApi.submitRequest(data),
    onSuccess: () => {
      queryClient.invalidateQueries(['portal-my-requests'])
      setRequestModalOpen(false)
      setInputValues({})
      setFeedback({ error: '', success: 'Certificate request submitted successfully for review.' })
      setTimeout(() => setFeedback({ error: '', success: '' }), 4000)
    },
    onError: (err) => {
      let errMsg = 'Failed to submit request.'
      if (err.response?.data?.detail) {
        errMsg = err.response.data.detail
      } else if (err.response?.data && typeof err.response.data === 'object') {
        const firstKey = Object.keys(err.response.data)[0]
        const val = err.response.data[firstKey]
        errMsg = Array.isArray(val) ? `${firstKey}: ${val[0]}` : String(val)
      }
      setFeedback({ error: errMsg, success: '' })
    },
  })

  const withdrawMutation = useMutation({
    mutationFn: (id) => certificatesApi.withdrawRequest(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['portal-my-requests'])
      setFeedback({ error: '', success: 'Request withdrawn.' })
      setTimeout(() => setFeedback({ error: '', success: '' }), 3000)
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || 'Failed to withdraw request.', success: '' })
    },
  })

  const currentStudent = students.find((s) => s.id === selectedStudentId) || students[0]
  const currentType = types.find((t) => t.code === selectedTypeCode) || types[0]

  const handleOpenRequestModal = (typeCode = '') => {
    const defaultCode = typeCode || selectedTypeCode || types[0]?.code || 'BONAFIDE'
    setSelectedTypeCode(defaultCode)
    setInputValues({})
    setFeedback({ error: '', success: '' })
    setRequestModalOpen(true)
  }

  const handleRequestSubmit = (e) => {
    e.preventDefault()
    if (!currentStudent) {
      setFeedback({ error: 'No student profile selected.', success: '' })
      return
    }
    const typeCode = selectedTypeCode || currentType?.code
    if (!typeCode) {
      setFeedback({ error: 'Please select a certificate type.', success: '' })
      return
    }
    submitRequestMutation.mutate({
      student_id: currentStudent.id,
      certificate_type_code: typeCode,
      input_values: inputValues,
    })
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">My Certificates</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Access and download permanently preserved official school certificates and track requests.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          {/* Child Selector for Parents */}
          {students.length > 1 && (
            <div className="flex items-center space-x-2">
              <label className="text-xs font-semibold text-muted-foreground">Student:</label>
              <AppSelect
                value={selectedStudentId}
                onChange={(e) => setSelectedStudentId(e.target.value)}
                className="px-3 py-1.5 text-xs font-semibold border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
              >
                {students.map((stu) => (
                  <option key={stu.id} value={stu.id}>
                    {stu.full_name} ({stu.admission_number})
                  </option>
                ))}
              </AppSelect>
            </div>
          )}

          <button
            type="button"
            onClick={() => handleOpenRequestModal()}
            className="px-4 py-2 text-xs font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl transition shadow-xs flex items-center space-x-1.5"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            <span>Request Certificate</span>
          </button>
        </div>
      </div>

      {feedback.success && (
        <div className="p-3 bg-primary/10 border border-primary/30 text-primary text-xs rounded-xl">
          {feedback.success}
        </div>
      )}
      {feedback.error && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-xl">
          {feedback.error}
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-border">
        <nav className="flex space-x-6">
          <button
            type="button"
            onClick={() => setActiveTab('certificates')}
            className={`py-3 px-1 text-sm font-semibold border-b-2 transition ${
              activeTab === 'certificates'
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
          >
            Issued Certificates ({certificates.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('requests')}
            className={`py-3 px-1 text-sm font-semibold border-b-2 transition ${
              activeTab === 'requests'
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
          >
            My Requests ({requests.length})
          </button>
        </nav>
      </div>

      {/* Certificates Tab */}
      {activeTab === 'certificates' && (
        <div className="space-y-4">
          {loadingCerts ? (
            <div className="py-12 text-center text-xs text-muted-foreground">Loading your certificates...</div>
          ) : certificates.length === 0 ? (
            <div className="py-12 text-center text-xs text-muted-foreground bg-background rounded-2xl border border-border p-8">
              No issued certificates found. You can request an attested certificate using the button above.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {certificates.map((cert) => (
                <div
                  key={cert.id}
                  className="bg-background border border-border rounded-2xl p-5 shadow-xs flex flex-col justify-between hover:border-border transition"
                >
                  <div>
                    <div className="flex items-start justify-between mb-3">
                      <div>
                        <span className="text-[10px] font-mono text-primary bg-primary/10 px-2 py-0.5 rounded">
                          {cert.certificate_type_code}
                        </span>
                        <h4 className="text-base font-bold text-foreground mt-1">{cert.certificate_type_name}</h4>
                        <div className="font-mono text-xs text-muted-foreground font-semibold">{cert.number}</div>
                      </div>
                      <Badge variant={cert.status === 'ISSUED' ? (cert.is_expired ? 'warning' : 'success') : 'danger'}>
                        {cert.status === 'ISSUED' ? (cert.is_expired ? 'Expired' : 'Valid') : 'Cancelled'}
                      </Badge>
                    </div>

                    <div className="space-y-1.5 text-xs text-muted-foreground border-t border-border pt-3">
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Student:</span>
                        <span className="font-semibold text-foreground">{cert.student_name}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Issue Date:</span>
                        <span>{cert.issued_at ? cert.issued_at.slice(0, 10) : '-'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Validity:</span>
                        <span>{cert.valid_until || 'Permanent'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Verification Code:</span>
                        <span className="font-mono text-primary">{cert.verification_code}</span>
                      </div>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-border mt-4 flex items-center space-x-2">
                    <button
                      type="button"
                      onClick={() => setSelectedCertId(cert.id)}
                      className="flex-1 py-2 px-3 text-xs font-semibold text-primary bg-primary/10 hover:bg-primary/15 rounded-xl transition flex items-center justify-center space-x-1"
                    >
                      <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                      </svg>
                      <span>Full Preview</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => certificatesApi.downloadPortalPdf(cert.id, cert.number)}
                      className="py-2 px-3 text-xs font-semibold text-foreground bg-muted hover:bg-muted rounded-xl transition flex items-center justify-center space-x-1"
                      title="Download PDF"
                    >
                      <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                      </svg>
                      <span>PDF</span>
                    </button>
                    {cert.is_expired && (
                      <button
                        type="button"
                        onClick={() => handleOpenRequestModal(cert.certificate_type_code)}
                        className="py-2 px-3 text-xs font-semibold text-amber-700 bg-amber-50 hover:bg-amber-100 rounded-xl transition"
                      >
                        Request Fresh
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Requests Tab */}
      {activeTab === 'requests' && (
        <div className="bg-background border border-border rounded-2xl shadow-xs overflow-hidden">
          {loadingReqs ? (
            <div className="py-12 text-center text-xs text-muted-foreground">Loading requests...</div>
          ) : requests.length === 0 ? (
            <div className="py-12 text-center text-xs text-muted-foreground">No requests submitted yet.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-muted/50 border-b border-border text-muted-foreground font-semibold uppercase tracking-wider text-[11px]">
                    <th className="py-3 px-4">Certificate Type</th>
                    <th className="py-3 px-4">Student</th>
                    <th className="py-3 px-4">Submitted Date</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Outcome / Details</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {requests.map((req) => (
                    <tr key={req.id} className="hover:bg-muted/50 transition">
                      <td className="py-3 px-4 font-bold text-foreground">{req.certificate_type_name}</td>
                      <td className="py-3 px-4 font-medium text-foreground">{req.student_name}</td>
                      <td className="py-3 px-4 text-muted-foreground">{new Date(req.created_at).toLocaleDateString()}</td>
                      <td className="py-3 px-4">
                        <Badge
                          variant={
                            req.status === 'APPROVED'
                              ? 'success'
                              : req.status === 'REJECTED'
                              ? 'danger'
                              : req.status === 'PENDING'
                              ? 'warning'
                              : 'neutral'
                          }
                        >
                          {req.status}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 text-muted-foreground">
                        {req.status === 'APPROVED' && req.issued_certificate_number && (
                          <span className="font-mono text-primary font-semibold">
                            Issued: {req.issued_certificate_number}
                          </span>
                        )}
                        {req.status === 'REJECTED' && (
                          <span className="text-rose-600 font-medium">
                            Reason: {req.rejection_reason}
                          </span>
                        )}
                        {req.status === 'PENDING' && (
                          <span className="text-muted-foreground italic">Under Administrative Review</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right">
                        {req.status === 'PENDING' && (
                          <button
                            type="button"
                            onClick={() => withdrawMutation.mutate(req.id)}
                            className="px-2.5 py-1 text-xs font-semibold text-rose-600 bg-rose-50 hover:bg-rose-100 rounded-lg transition"
                          >
                            Withdraw
                          </button>
                        )}
                        {req.status === 'APPROVED' && req.issued_certificate && (
                          <button
                            type="button"
                            onClick={() => certificatesApi.downloadPortalPdf(req.issued_certificate, req.issued_certificate_number)}
                            className="px-2.5 py-1 text-xs font-semibold text-primary bg-primary/10 hover:bg-primary/15 rounded-lg transition"
                          >
                            Download PDF
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Request Modal */}
      {requestModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="bg-background rounded-2xl max-w-lg w-full p-6 shadow-xl border border-border">
            <h4 className="text-lg font-bold text-foreground mb-1">Request an Official Certificate</h4>
            <p className="text-xs text-muted-foreground mb-4">
              Submit a formal request for an attested document. Administration will review and issue.
            </p>

            {currentStudent?.status !== 'ACTIVE' && (
              <div className="p-3 mb-4 bg-amber-50 border border-amber-200 text-amber-800 text-xs rounded-xl">
                Warning: Student status is <strong>{currentStudent?.status}</strong>. Most certificate types require active enrolment.
              </div>
            )}

            <form onSubmit={handleRequestSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">Certificate Type</label>
                <AppSelect
                  value={selectedTypeCode || currentType?.code || ''}
                  onChange={(e) => {
                    setSelectedTypeCode(e.target.value)
                    setInputValues({})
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

              {currentType?.requires_inputs?.length > 0 && (
                <div className="p-3 bg-muted/50 rounded-xl border border-border space-y-2">
                  <span className="text-xs font-bold text-foreground block">Required Details</span>
                  {currentType.requires_inputs.map((inp) => (
                    <div key={inp}>
                      <label className="block text-xs font-semibold text-foreground mb-1">
                        {inp.replace(/_/g, ' ').toUpperCase()}
                      </label>
                      <input
                        type={inp.includes('date') ? 'date' : 'text'}
                        value={inputValues[inp] || ''}
                        onChange={(e) => setInputValues({ ...inputValues, [inp]: e.target.value })}
                        placeholder={`Provide ${inp}...`}
                        className="w-full px-3 py-2 text-sm border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
                        required
                      />
                    </div>
                  ))}
                </div>
              )}

              <div className="flex items-center justify-end space-x-3 pt-4 border-t border-border">
                <button
                  type="button"
                  onClick={() => setRequestModalOpen(false)}
                  className="px-4 py-2 text-sm font-semibold text-muted-foreground hover:text-foreground"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitRequestMutation.isLoading}
                  className="px-5 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl transition shadow-xs"
                >
                  {submitRequestMutation.isLoading ? 'Submitting...' : 'Submit Request'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Full Page Certificate Preview Modal */}
      <CertificateDetailModal
        certificateId={selectedCertId}
        onClose={() => setSelectedCertId(null)}
      />
    </div>
  )
}
