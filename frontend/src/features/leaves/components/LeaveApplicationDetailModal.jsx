import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import leavesApi from '../api/leavesApi'
import Modal from '@/components/ui/AppModal'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import Alert from '@/components/ui/AppAlert'

export default function LeaveApplicationDetailModal({
  isOpen,
  onClose,
  application,
  isSchoolAdmin = false,
  onOpenApprovalModal,
  onOpenCancellationModal,
}) {
  const queryClient = useQueryClient()
  const [rejecting, setRejecting] = useState(false)
  const [rejectRemarks, setRejectRemarks] = useState('')
  const [errorMsg, setErrorMsg] = useState('')

  const rejectMutation = useMutation({
    mutationFn: () => leavesApi.rejectApplication(application.id, { remarks: rejectRemarks }),
    onSuccess: () => {
      queryClient.invalidateQueries(['leave-applications'])
      queryClient.invalidateQueries(['leave-dashboard-metrics'])
      setRejecting(false)
      onClose()
    },
    onError: (err) => {
      const data = err.response?.data
      setErrorMsg(typeof data === 'object' ? Object.values(data).flat().join(' ') : err.message)
    },
  })

  if (!application) return null

  const getStatusBadgeVariant = (status) => {
    switch (status) {
      case 'APPROVED':
        return 'success'
      case 'PENDING':
        return 'warning'
      case 'CANCEL_REQUESTED':
        return 'warning'
      case 'REJECTED':
      case 'CANCELLED':
        return 'danger'
      default:
        return 'default'
    }
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Leave Application Dossier"
      maxWidth="max-w-2xl"
    >
      <div className="space-y-5">
        {errorMsg && (
          <Alert variant="danger" onClose={() => setErrorMsg('')}>
            {errorMsg}
          </Alert>
        )}

        {/* Header Summary */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-border">
          <div>
            <h4 className="text-base font-bold text-foreground">{application.staff_name}</h4>
            <div className="text-xs text-muted-foreground">
              Employee ID: <strong className="text-foreground">{application.staff_employee_id}</strong>
              {application.department_name && ` | Dept: ${application.department_name}`}
              {application.designation_name && ` | ${application.designation_name}`}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant={getStatusBadgeVariant(application.status)}>
              {application.status_display}
            </Badge>
            <Badge variant={application.is_paid ? 'primary' : 'default'}>
              {application.is_paid ? 'Paid' : 'Unpaid'}
            </Badge>
          </div>
        </div>

        {/* Schedule & Duration Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-muted/50 p-3.5 rounded-xl border border-border text-xs">
          <div>
            <span className="text-muted-foreground block uppercase tracking-wider text-[10px] font-semibold">
              Leave Classification
            </span>
            <span className="font-bold text-foreground">{application.leave_type_name}</span>
          </div>

          <div>
            <span className="text-muted-foreground block uppercase tracking-wider text-[10px] font-semibold">
              Chargeable Days
            </span>
            <span className="font-bold text-primary text-sm">
              {application.applied_days} day(s)
            </span>
          </div>

          <div>
            <span className="text-muted-foreground block uppercase tracking-wider text-[10px] font-semibold">
              Dates
            </span>
            <span className="font-semibold text-foreground">
              {application.start_date === application.end_date
                ? application.start_date
                : `${application.start_date} → ${application.end_date}`}
            </span>
            {application.is_half_day && (
              <span className="text-[10px] text-muted-foreground block">
                ({application.half_day_period === 'FIRST_HALF' ? 'Morning Half' : 'Afternoon Half'})
              </span>
            )}
          </div>

          <div>
            <span className="text-muted-foreground block uppercase tracking-wider text-[10px] font-semibold">
              Policy Academic Year
            </span>
            <span className="font-semibold text-foreground">{application.academic_year_name}</span>
          </div>
        </div>

        {/* Reason & Explanations */}
        <div className="space-y-3 text-xs">
          <div>
            <span className="font-semibold text-foreground block mb-1">Reason for Leave:</span>
            <div className="p-3 bg-background border border-border rounded-lg text-foreground">
              {application.reason}
            </div>
          </div>

          {application.past_date_explanation && (
            <div>
              <span className="font-semibold text-amber-900 block mb-1">Past-Date Explanation:</span>
              <div className="p-3 bg-amber-50/50 border border-amber-200 rounded-lg text-amber-950">
                {application.past_date_explanation}
              </div>
            </div>
          )}

          {application.has_document && (
            <div>
              <span className="font-semibold text-foreground block mb-1">Supporting Document:</span>
              <a
                href={leavesApi.getDocumentDownloadUrl(application.id)}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-primary/30 bg-primary/10 text-primary font-semibold hover:bg-primary/15 transition"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                View / Download {application.document_name || 'Document'}
              </a>
            </div>
          )}
        </div>

        {/* Audit & Workflow Decision History */}
        <div className="pt-3 border-t border-border space-y-2 text-[11px] text-muted-foreground">
          <div>Submitted on: {new Date(application.submitted_at).toLocaleString()}</div>

          {application.decided_at && (
            <div className="p-2.5 rounded-lg bg-muted/50 border border-border text-foreground space-y-0.5">
              <div className="font-semibold">
                Decision: {application.status_display} by {application.decided_by_name || 'School Admin'} on{' '}
                {new Date(application.decided_at).toLocaleString()}
              </div>
              {application.decision_remarks && (
                <div className="italic text-muted-foreground">Remarks: "{application.decision_remarks}"</div>
              )}
            </div>
          )}

          {application.cancellation_requested_at && (
            <div className="p-2.5 rounded-lg bg-amber-50/60 border border-amber-200 text-amber-900 space-y-0.5">
              <div className="font-semibold">
                Cancellation Requested on: {new Date(application.cancellation_requested_at).toLocaleString()}
              </div>
              <div className="italic">Reason: "{application.cancellation_reason}"</div>
              {application.cancellation_decided_at && (
                <div className="pt-1 text-[11px] border-t border-amber-200 text-muted-foreground">
                  Decided by {application.cancellation_decided_by_name || 'Admin'} on{' '}
                  {new Date(application.cancellation_decided_at).toLocaleString()} ({application.cancellation_remarks})
                </div>
              )}
            </div>
          )}
        </div>

        {/* Reject Panel for Admin */}
        {rejecting && (
          <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg space-y-2">
            <label className="block text-xs font-semibold text-rose-900 uppercase tracking-wider">
              Rejection Remarks (Optional)
            </label>
            <input
              type="text"
              value={rejectRemarks}
              onChange={(e) => setRejectRemarks(e.target.value)}
              placeholder="State reason for rejection..."
              className="w-full text-sm rounded-lg border border-rose-300 p-2 bg-background text-foreground"
            />
            <div className="flex justify-end gap-2 pt-1">
              <Button size="sm" variant="secondary" onClick={() => setRejecting(false)}>
                Cancel
              </Button>
              <Button
                size="sm"
                variant="danger"
                disabled={rejectMutation.isPending}
                onClick={() => rejectMutation.mutate()}
              >
                {rejectMutation.isPending ? 'Rejecting...' : 'Confirm Rejection'}
              </Button>
            </div>
          </div>
        )}

        {/* Footer Actions */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-border">
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>

          <div className="flex items-center gap-2">
            {/* School Admin: Pending Actions */}
            {isSchoolAdmin && application.status === 'PENDING' && !rejecting && (
              <>
                <Button
                  variant="secondary"
                  className="text-rose-600 hover:bg-rose-50"
                  onClick={() => setRejecting(true)}
                >
                  Reject
                </Button>
                <Button variant="primary" onClick={() => onOpenApprovalModal(application)}>
                  Approve Application
                </Button>
              </>
            )}

            {/* School Admin: Cancellation Decision */}
            {isSchoolAdmin && application.status === 'CANCEL_REQUESTED' && (
              <Button variant="primary" onClick={() => onOpenCancellationModal(application, true)}>
                Decide Cancellation Request
              </Button>
            )}

            {/* Staff or Admin: Request Cancellation */}
            {application.status === 'PENDING' && !isSchoolAdmin && (
              <Button
                variant="secondary"
                className="text-rose-600 hover:bg-rose-50"
                onClick={() => onOpenCancellationModal(application, false)}
              >
                Cancel Application
              </Button>
            )}

            {application.status === 'APPROVED' && (
              <Button
                variant="secondary"
                className="text-rose-600 hover:bg-rose-50"
                onClick={() => onOpenCancellationModal(application, false)}
              >
                Request Cancellation
              </Button>
            )}
          </div>
        </div>
      </div>
    </Modal>
  )
}

