import { useState, useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import leavesApi from '../api/leavesApi'
import Modal from '../../../components/ui/Modal'
import Button from '../../../components/ui/Button'
import Alert from '../../../components/ui/Alert'
import Badge from '../../../components/ui/Badge'

export default function LeaveApprovalModal({
  isOpen,
  onClose,
  application,
}) {
  const queryClient = useQueryClient()
  const [remarks, setRemarks] = useState('')
  const [confirmConflicts, setConfirmConflicts] = useState(false)
  const [allowNegative, setAllowNegative] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')

  // Fetch attendance conflicts
  const { data: conflictsData, isLoading: isConflictsLoading } = useQuery({
    queryKey: ['attendance-conflicts', application?.id],
    queryFn: () => leavesApi.getAttendanceConflicts(application.id),
    enabled: Boolean(isOpen && application?.id),
  })

  useEffect(() => {
    if (isOpen) {
      setRemarks('')
      setConfirmConflicts(false)
      setAllowNegative(false)
      setErrorMsg('')
    }
  }, [isOpen])

  const mutation = useMutation({
    mutationFn: () =>
      leavesApi.approveApplication(application.id, {
        remarks,
        confirm_attendance_conflicts: confirmConflicts,
        allow_negative_balance: allowNegative,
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
      if (typeof data === 'object') {
        setErrorMsg(data.detail || Object.values(data).flat().join(' '))
      } else {
        setErrorMsg(err.message || 'Failed to approve application.')
      }
    },
  })

  if (!application) return null

  const hasConflicts = conflictsData?.has_conflicts

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Review & Approve Leave Application"
      maxWidth="max-w-xl"
    >
      <div className="space-y-4">
        {errorMsg && (
          <Alert variant="danger" onClose={() => setErrorMsg('')}>
            {errorMsg}
          </Alert>
        )}

        {/* Application Summary Card */}
        <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 text-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-bold text-slate-800 text-sm">{application.staff_name}</span>
            <Badge variant="primary">{application.leave_type_name}</Badge>
          </div>

          <div className="grid grid-cols-2 gap-2 text-slate-600">
            <div>
              Employee ID: <strong className="text-slate-900">{application.staff_employee_id}</strong>
            </div>
            <div>
              Duration: <strong className="text-indigo-700">{application.applied_days} day(s)</strong>
              {application.is_half_day && ' (Half Day)'}
            </div>
            <div>
              Period: <strong>{application.start_date}</strong> to <strong>{application.end_date}</strong>
            </div>
            <div>
              Academic Year: <strong>{application.academic_year_name}</strong>
            </div>
          </div>

          <div className="pt-2 border-t border-slate-200 text-slate-700">
            <strong>Reason:</strong> {application.reason}
          </div>

          {application.past_date_explanation && (
            <div className="p-2 bg-amber-50 rounded-md border border-amber-200 text-amber-900">
              <strong>Past-Date Explanation:</strong> {application.past_date_explanation}
            </div>
          )}

          {application.has_document && (
            <div className="pt-1">
              <a
                href={leavesApi.getDocumentDownloadUrl(application.id)}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-indigo-600 hover:text-indigo-800 font-semibold"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                View Supporting Document ({application.document_name || 'Attachment'})
              </a>
            </div>
          )}
        </div>

        {/* Attendance Conflicts Notice */}
        {isConflictsLoading ? (
          <div className="p-3 text-center text-xs text-slate-500">
            Checking attendance records for affected dates...
          </div>
        ) : hasConflicts ? (
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg space-y-2">
            <div className="flex items-center gap-2 text-xs font-bold text-amber-900">
              <svg className="w-4 h-4 text-amber-600 shrink-0" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
              <span>Attendance Conflict Detected ({conflictsData.conflict_count} record(s))</span>
            </div>
            <p className="text-[11px] text-amber-800">
              Staff attendance has already been recorded for one or more dates in this leave period.
              Approving will update their status to <strong>On Leave</strong> and record an official audit correction.
            </p>
            <div className="max-h-28 overflow-y-auto border border-amber-200 rounded bg-white p-2 text-[11px] space-y-1">
              {conflictsData.conflicts.map((c, i) => (
                <div key={i} className="flex items-center justify-between">
                  <span>{c.date}</span>
                  <Badge variant="warning">{c.status_display}</Badge>
                </div>
              ))}
            </div>

            <label className="flex items-center gap-2 pt-1 cursor-pointer text-xs font-semibold text-amber-950">
              <input
                type="checkbox"
                checked={confirmConflicts}
                onChange={(e) => setConfirmConflicts(e.target.checked)}
                className="w-4 h-4 rounded text-indigo-600 focus:ring-indigo-500"
              />
              <span>I authorize updating these dates to 'On Leave' with audit corrections.</span>
            </label>
          </div>
        ) : null}

        {/* Remarks Input */}
        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
            Approval Remarks / Notes (Optional)
          </label>
          <input
            type="text"
            value={remarks}
            onChange={(e) => setRemarks(e.target.value)}
            placeholder="e.g., Authorized as per staff handbook..."
            className="w-full text-sm rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-200">
          <Button variant="secondary" onClick={onClose} disabled={mutation.isPending}>
            Cancel
          </Button>
          <Button
            variant="primary"
            disabled={mutation.isPending || (hasConflicts && !confirmConflicts)}
            onClick={() => mutation.mutate()}
          >
            {mutation.isPending ? 'Approving...' : 'Confirm Approval'}
          </Button>
        </div>
      </div>
    </Modal>
  )
}

