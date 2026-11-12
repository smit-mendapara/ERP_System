import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import leavesApi from '../api/leavesApi'
import Modal from '../../../components/ui/Modal'
import Button from '../../../components/ui/Button'
import Alert from '../../../components/ui/Alert'

export default function LeaveCancellationModal({
  isOpen,
  onClose,
  application,
  isDeciding = false, // True if admin is deciding an existing cancellation request
}) {
  const queryClient = useQueryClient()
  const [reason, setReason] = useState('')
  const [remarks, setRemarks] = useState('')
  const [errorMsg, setErrorMsg] = useState('')

  // Request cancellation mutation (staff or admin)
  const requestMutation = useMutation({
    mutationFn: () => leavesApi.requestCancellation(application.id, { reason }),
    onSuccess: () => {
      queryClient.invalidateQueries(['leave-applications'])
      queryClient.invalidateQueries(['leave-balances'])
      queryClient.invalidateQueries(['leave-dashboard-metrics'])
      queryClient.invalidateQueries(['staff-attendance-sheet'])
      onClose()
    },
    onError: (err) => {
      const data = err.response?.data
      setErrorMsg(typeof data === 'object' ? Object.values(data).flat().join(' ') : err.message)
    },
  })

  // Admin decide cancellation mutation
  const decideMutation = useMutation({
    mutationFn: (isApproved) =>
      leavesApi.decideCancellation(application.id, {
        is_approved: isApproved,
        remarks,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries(['leave-applications'])
      queryClient.invalidateQueries(['leave-balances'])
      queryClient.invalidateQueries(['leave-dashboard-metrics'])
      queryClient.invalidateQueries(['staff-attendance-sheet'])
      onClose()
    },
    onError: (err) => {
      const data = err.response?.data
      setErrorMsg(typeof data === 'object' ? Object.values(data).flat().join(' ') : err.message)
    },
  })

  if (!application) return null

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isDeciding ? 'Decide Leave Cancellation Request' : 'Request Leave Cancellation'}
      maxWidth="max-w-md"
    >
      <div className="space-y-4">
        {errorMsg && (
          <Alert variant="danger" onClose={() => setErrorMsg('')}>
            {errorMsg}
          </Alert>
        )}

        <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 text-xs space-y-1">
          <div>
            Staff: <strong>{application.staff_name}</strong> ({application.staff_employee_id})
          </div>
          <div>
            Leave: <strong>{application.leave_type_name}</strong> ({application.applied_days} day(s))
          </div>
          <div>
            Dates: {application.start_date} to {application.end_date}
          </div>
        </div>

        {isDeciding ? (
          // Admin Decision Flow
          <div className="space-y-3">
            <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-900 space-y-1">
              <strong>Staff Stated Reason for Cancellation:</strong>
              <p className="text-slate-700 italic">"{application.cancellation_reason || 'No details provided.'}"</p>
            </div>

            <p className="text-xs text-slate-500">
              Approving cancellation will safely reverse the leave balance deduction and revert affected
              attendance records.
            </p>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                Admin Remarks (Optional)
              </label>
              <input
                type="text"
                value={remarks}
                onChange={(e) => setRemarks(e.target.value)}
                placeholder="Reason or notes for decision..."
                className="w-full text-sm rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-200">
              <Button variant="secondary" onClick={onClose} disabled={decideMutation.isPending}>
                Cancel
              </Button>
              <Button
                variant="secondary"
                disabled={decideMutation.isPending}
                onClick={() => decideMutation.mutate(false)}
                className="text-rose-600 hover:bg-rose-50"
              >
                Reject Cancellation
              </Button>
              <Button
                variant="primary"
                disabled={decideMutation.isPending}
                onClick={() => decideMutation.mutate(true)}
              >
                Approve Cancellation
              </Button>
            </div>
          </div>
        ) : (
          // Staff Cancellation Request Flow
          <div className="space-y-3">
            <p className="text-xs text-slate-600">
              {application.status === 'PENDING'
                ? 'Since this application is pending approval, it will be cancelled immediately.'
                : 'Since this application is already approved, your request will be submitted to School Admin for review.'}
            </p>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                Reason for Cancellation *
              </label>
              <textarea
                rows={3}
                required
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Please state why you wish to cancel this leave application..."
                className="w-full text-sm rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-200">
              <Button variant="secondary" onClick={onClose} disabled={requestMutation.isPending}>
                Dismiss
              </Button>
              <Button
                variant="danger"
                disabled={requestMutation.isPending || !reason.trim()}
                onClick={() => requestMutation.mutate()}
              >
                {requestMutation.isPending ? 'Submitting...' : 'Confirm Cancellation'}
              </Button>
            </div>
          </div>
        )}
      </div>
    </Modal>
  )
}

