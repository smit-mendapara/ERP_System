import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import Badge from '../../../components/ui/Badge'

export default function CertificateRequestsTab() {
  const queryClient = useQueryClient()
  const [statusFilter, setStatusFilter] = useState('PENDING')
  const [rejectModalOpen, setRejectModalOpen] = useState(false)
  const [activeRequest, setActiveRequest] = useState(null)
  const [rejectionReason, setRejectionReason] = useState('')
  const [feedback, setFeedback] = useState({ error: '', success: '' })

  const { data: requests = [], isLoading } = useQuery({
    queryKey: ['certificate-requests', statusFilter],
    queryFn: () => certificatesApi.getRequests({ status: statusFilter || undefined }),
  })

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
          <h3 className="text-lg font-bold text-slate-900">Portal Request Review Queue</h3>
          <p className="text-sm text-slate-500">
            Review and action certificate requests submitted by students and parents.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          {['PENDING', 'APPROVED', 'REJECTED', 'ALL'].map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st === 'ALL' ? '' : st)}
              className={`px-3 py-1.5 text-xs font-semibold rounded-xl transition ${
                (st === 'ALL' && !statusFilter) || statusFilter === st
                  ? 'bg-indigo-600 text-white shadow-xs'
                  : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {feedback.success && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl">
          {feedback.success}
        </div>
      )}
      {feedback.error && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-xl">
          {feedback.error}
        </div>
      )}

      {/* Table */}
      <div className="bg-white border border-slate-200 rounded-2xl shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-12 text-center text-xs text-slate-400">Loading request queue...</div>
        ) : requests.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-400">
            No certificate requests found for this filter.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50/75 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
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
                  <tr key={req.id} className="hover:bg-slate-50/60 transition">
                    <td className="py-3 px-4">
                      <div className="font-bold text-slate-900">{req.student_name}</div>
                      <div className="text-[11px] text-slate-400 font-mono">{req.admission_number}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-semibold text-slate-800">{req.certificate_type_name}</span>
                      <span className="block text-[10px] font-mono text-indigo-600">{req.certificate_type_code}</span>
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-medium text-slate-700">{req.requested_by_name}</span>
                      <span className="block text-[10px] text-slate-400 capitalize">{req.requested_by_role}</span>
                    </td>
                    <td className="py-3 px-4 text-slate-600">
                      {new Date(req.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 px-4">
                      {getStatusBadge(req.status)}
                    </td>
                    <td className="py-3 px-4 max-w-xs truncate text-slate-600">
                      {req.input_values && Object.keys(req.input_values).length > 0 ? (
                        <div className="space-y-0.5">
                          {Object.entries(req.input_values).map(([k, v]) => (
                            <div key={k} className="text-[11px]">
                              <span className="text-slate-400">{k}:</span> <strong>{String(v)}</strong>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <span className="text-slate-400 italic">None</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2">
                      {req.status === 'PENDING' ? (
                        <>
                          <button
                            type="button"
                            onClick={() => approveMutation.mutate(req.id)}
                            disabled={approveMutation.isLoading}
                            className="px-3 py-1 text-xs font-semibold text-white bg-emerald-600 hover:bg-emerald-700 rounded-lg transition shadow-2xs"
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
                        <span className="text-[11px] text-slate-400">
                          {req.status === 'APPROVED' && req.issued_certificate_number ? (
                            <span className="font-mono text-indigo-600 font-semibold">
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
        )}
      </div>

      {/* Reject Modal */}
      {rejectModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-slate-200">
            <h4 className="text-base font-bold text-slate-900 mb-1">Reject Certificate Request</h4>
            <p className="text-xs text-slate-500 mb-3">
              Provide a clear reason for rejection. This explanation will be displayed directly to the requester.
            </p>
            <textarea
              rows={3}
              placeholder="Mandatory reason for rejection..."
              value={rejectionReason}
              onChange={(e) => setRejectionReason(e.target.value)}
              className="w-full p-2.5 text-xs border border-slate-200 rounded-xl focus:ring-2 focus:ring-rose-500 focus:outline-hidden"
              required
            />
            <div className="flex justify-end space-x-2 mt-4">
              <button
                type="button"
                onClick={() => setRejectModalOpen(false)}
                className="px-3 py-1.5 text-xs font-semibold text-slate-600 hover:text-slate-800"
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
