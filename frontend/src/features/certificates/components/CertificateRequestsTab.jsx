import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import Badge from '@/components/ui/AppBadge'
import AppPagination from '@/components/ui/AppPagination'

export default function CertificateRequestsTab() {
  const queryClient = useQueryClient()
  const [statusFilter, setStatusFilter] = useState('PENDING')
  const [page, setPage] = useState(1)
  const [rejectModalOpen, setRejectModalOpen] = useState(false)
  const [activeRequest, setActiveRequest] = useState(null)
  const [rejectionReason, setRejectionReason] = useState('')
  const [feedback, setFeedback] = useState({ error: '', success: '' })

  const { data: requestsResponse, isLoading } = useQuery({
    queryKey: ['certificate-requests', statusFilter, page],
    queryFn: () => certificatesApi.getRequests({ status: statusFilter || undefined, page }),
  })

  const requests = requestsResponse?.results || (Array.isArray(requestsResponse) ? requestsResponse : [])
  const totalCount = requestsResponse?.count ?? requests.length
  const totalPages = Math.ceil(totalCount / 20) || 1

  const approveMutation = useMutation({
    mutationFn: (id) => certificatesApi.approveRequest(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['certificate-requests'])
      queryClient.invalidateQueries(['certificates-register'])
      setFeedback({ error: '', success: 'Request approved and certificate issued!' })
      setTimeout(() => setFeedback({ error: '', success: '' }), 3500)
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || 'Failed to approve request.', success: '' })
    },
  })

  const rejectMutation = useMutation({
    mutationFn: ({ id, reason }) => certificatesApi.rejectRequest(id, reason),
    onSuccess: () => {
      queryClient.invalidateQueries(['certificate-requests'])
      setRejectModalOpen(false)
      setActiveRequest(null)
      setRejectionReason('')
      setFeedback({ error: '', success: 'Request rejected.' })
      setTimeout(() => setFeedback({ error: '', success: '' }), 3500)
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || 'Failed to reject request.', success: '' })
    },
  })

  const getStatusBadge = (status) => {
    switch (status) {
      case 'PENDING':
        return <Badge variant="warning">Pending Review</Badge>
      case 'APPROVED':
        return <Badge variant="success">Approved</Badge>
      case 'REJECTED':
        return <Badge variant="danger">Rejected</Badge>
      case 'WITHDRAWN':
        return <Badge variant="neutral">Withdrawn</Badge>
      default:
        return <Badge variant="neutral">{status}</Badge>
    }
  }

  return (
    <div className="space-y-4">
      {/* Header and Filter Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold text-foreground">Portal Request Review Queue</h3>
          <p className="text-sm text-muted-foreground">
            Review and action certificate requests submitted by students and parents.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          {['PENDING', 'APPROVED', 'REJECTED', 'ALL'].map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => {
                setStatusFilter(st === 'ALL' ? '' : st)
                setPage(1)
              }}
              className={`px-3 py-1.5 text-xs font-semibold rounded-xl transition ${(st === 'ALL' && !statusFilter) || statusFilter === st
                  ? 'bg-primary text-white shadow-xs'
                  : 'bg-background border border-border text-muted-foreground hover:bg-muted/50'
                }`}
            >
              {st}
            </button>
          ))}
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

      {/* Table */}
      <div className="bg-background border border-border rounded-2xl shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-12 text-center text-xs text-muted-foreground">Loading request queue...</div>
        ) : requests.length === 0 ? (
          <div className="py-12 text-center text-xs text-muted-foreground">
            No certificate requests found for this filter.
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-muted/50 border-b border-border text-muted-foreground font-semibold uppercase tracking-wider text-[11px]">
                    <th className="py-3 px-4">Student</th>
                    <th className="py-3 px-4">Certificate Type</th>
                    <th className="py-3 px-4">Requested By</th>
                    <th className="py-3 px-4">Submitted Date</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Custom Details</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {requests.map((req) => (
                    <tr key={req.id} className="hover:bg-muted/50 transition">
                      <td className="py-3 px-4">
                        <div className="font-bold text-foreground">{req.student_name}</div>
                        <div className="text-[11px] text-muted-foreground font-mono">{req.admission_number}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span className="font-semibold text-foreground">{req.certificate_type_name}</span>
                        <span className="block text-[10px] font-mono text-primary">{req.certificate_type_code}</span>
                      </td>
                      <td className="py-3 px-4">
                        <span className="font-medium text-foreground">{req.requested_by_name}</span>
                        <span className="block text-[10px] text-muted-foreground capitalize">{req.requested_by_role}</span>
                      </td>
                      <td className="py-3 px-4 text-muted-foreground">
                        {new Date(req.created_at).toLocaleDateString()}
                      </td>
                      <td className="py-3 px-4">
                        {getStatusBadge(req.status)}
                      </td>
                      <td className="py-3 px-4 max-w-xs truncate text-muted-foreground">
                        {req.input_values && Object.keys(req.input_values).length > 0 ? (
                          <div className="space-y-0.5">
                            {Object.entries(req.input_values).map(([k, v]) => (
                              <div key={k} className="text-[11px]">
                                <span className="text-muted-foreground">{k}:</span> <strong>{String(v)}</strong>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <span className="text-muted-foreground italic">None</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right space-x-2">
                        {req.status === 'PENDING' ? (
                          <>
                            <button
                              type="button"
                              onClick={() => approveMutation.mutate(req.id)}
                              disabled={approveMutation.isLoading}
                              className="px-3 py-1 text-xs font-semibold text-white bg-primary hover:bg-emerald-700 rounded-lg transition shadow-2xs"
                            >
                              Approve & Issue
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setActiveRequest(req)
                                setRejectModalOpen(true)
                              }}
                              className="px-3 py-1 text-xs font-semibold text-rose-600 bg-rose-50 hover:bg-rose-100 rounded-lg transition"
                            >
                              Reject
                            </button>
                          </>
                        ) : (
                          <span className="text-[11px] text-muted-foreground">
                            {req.status === 'APPROVED' && req.issued_certificate_number ? (
                              <span className="font-mono text-primary font-semibold">
                                {req.issued_certificate_number}
                              </span>
                            ) : (
                              req.rejection_reason || 'Resolved'
                            )}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <AppPagination
              page={page}
              totalPages={totalPages}
              totalCount={totalCount}
              onPageChange={setPage}
            />
          </>
        )}
      </div>

      {/* Reject Modal */}
      {rejectModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="bg-background rounded-2xl max-w-md w-full p-6 shadow-xl border border-border">
            <h4 className="text-base font-bold text-foreground mb-1">Reject Certificate Request</h4>
            <p className="text-xs text-muted-foreground mb-3">
              Provide a clear reason for rejection. This explanation will be displayed directly to the requester.
            </p>
            <textarea
              rows={3}
              placeholder="Mandatory reason for rejection..."
              value={rejectionReason}
              onChange={(e) => setRejectionReason(e.target.value)}
              className="w-full p-2.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-rose-500 focus:outline-hidden"
              required
            />
            <div className="flex justify-end space-x-2 mt-4">
              <button
                type="button"
                onClick={() => setRejectModalOpen(false)}
                className="px-3 py-1.5 text-xs font-semibold text-muted-foreground hover:text-foreground"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={rejectMutation.isLoading || !rejectionReason.trim()}
                onClick={() => rejectMutation.mutate({ id: activeRequest.id, reason: rejectionReason })}
                className="px-4 py-1.5 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-700 rounded-xl transition"
              >
                {rejectMutation.isLoading ? 'Rejecting...' : 'Confirm Rejection'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
