import { useState, useEffect, useMemo } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import leavesApi from '../api/leavesApi'
import Modal from '@/components/ui/AppModal'
import Button from '@/components/ui/AppButton'
import Alert from '@/components/ui/AppAlert'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
export default function ApplyLeaveModal({
  isOpen,
  onClose,
  academicYears = [],
  leaveTypes = [],
  balances = [],
  defaultAcademicYearId = '',
  staffId = null, // Optional for admin applying on behalf of staff
}) {
  const queryClient = useQueryClient()
  const todayStr = useMemo(() => new Date().toISOString().split('T')[0], [])

  const [formData, setFormData] = useState({
    academic_year: defaultAcademicYearId,
    leave_type: leaveTypes[0]?.id || '',
    start_date: todayStr,
    end_date: todayStr,
    is_half_day: false,
    half_day_period: 'FIRST_HALF',
    reason: '',
    past_date_explanation: '',
  })

  const [selectedFile, setSelectedFile] = useState(null)
  const [calculation, setCalculation] = useState(null)
  const [isCalculating, setIsCalculating] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')

  // Current selected leave type
  const selectedLeaveType = useMemo(() => {
    return leaveTypes.find((lt) => lt.id === formData.leave_type) || leaveTypes[0]
  }, [leaveTypes, formData.leave_type])

  // Current selected leave balance
  const currentBalance = useMemo(() => {
    if (!selectedLeaveType) return null
    return balances.find((b) => b.leave_type_id === selectedLeaveType.id)
  }, [balances, selectedLeaveType])

  // Is past date application
  const isPastDate = formData.start_date && formData.start_date < todayStr

  // Reset form when modal opens
  useEffect(() => {
    if (isOpen) {
      setFormData({
        academic_year: defaultAcademicYearId || academicYears.find((y) => y.is_active)?.id || academicYears[0]?.id || '',
        leave_type: leaveTypes[0]?.id || '',
        start_date: todayStr,
        end_date: todayStr,
        is_half_day: false,
        half_day_period: 'FIRST_HALF',
        reason: '',
        past_date_explanation: '',
      })
      setSelectedFile(null)
      setCalculation(null)
      setErrorMsg('')
    }
  }, [isOpen, defaultAcademicYearId, academicYears, leaveTypes, todayStr])

  // Trigger calculation when dates or half-day flags change
  useEffect(() => {
    if (!isOpen || !formData.start_date || !formData.end_date) return

    if (formData.end_date < formData.start_date) {
      setCalculation(null)
      return
    }

    let isMounted = true
    setIsCalculating(true)

    leavesApi
      .calculateDays({
        start_date: formData.start_date,
        end_date: formData.end_date,
        is_half_day: formData.is_half_day,
      })
      .then((res) => {
        if (isMounted) {
          setCalculation(res)
          setIsCalculating(false)
        }
      })
      .catch((err) => {
        if (isMounted) {
          setCalculation(null)
          setIsCalculating(false)
        }
      })

    return () => {
      isMounted = false
    }
  }, [isOpen, formData.start_date, formData.end_date, formData.is_half_day])

  const mutation = useMutation({
    mutationFn: (data) => leavesApi.applyLeave(data),
    onSuccess: () => {
      queryClient.invalidateQueries(['leave-applications'])
      queryClient.invalidateQueries(['leave-balances'])
      queryClient.invalidateQueries(['leave-dashboard-metrics'])
      onClose()
    },
    onError: (err) => {
      const data = err.response?.data
      if (typeof data === 'object') {
        setErrorMsg(Object.values(data).flat().join(' '))
      } else {
        setErrorMsg(err.message || 'Failed to submit leave application.')
      }
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setErrorMsg('')

    if (formData.end_date < formData.start_date) {
      setErrorMsg('End date cannot be earlier than start date.')
      return
    }

    if (isPastDate && !formData.past_date_explanation.trim()) {
      setErrorMsg('An explanation is mandatory for leave applications covering past dates.')
      return
    }

    if (selectedLeaveType?.is_document_required && !selectedFile) {
      setErrorMsg(`A supporting document is mandatory for ${selectedLeaveType.name}.`)
      return
    }

    if (calculation && calculation.chargeable_days <= 0) {
      setErrorMsg('The selected date range contains no working days (all dates are holidays or weekends).')
      return
    }

    // Check balance for paid leave
    if (
      selectedLeaveType?.is_paid &&
      currentBalance &&
      calculation &&
      Number(calculation.chargeable_days) > Number(currentBalance.remaining_balance)
    ) {
      setErrorMsg(
        `Insufficient leave balance. You have ${currentBalance.remaining_balance} day(s) remaining for ${selectedLeaveType.name}, but requested ${calculation.chargeable_days} day(s).`
      )
      return
    }

    const payload = new FormData()
    payload.append('leave_type', formData.leave_type)
    payload.append('academic_year', formData.academic_year)
    payload.append('start_date', formData.start_date)
    payload.append('end_date', formData.end_date)
    payload.append('is_half_day', formData.is_half_day ? 'true' : 'false')
    if (formData.is_half_day) {
      payload.append('half_day_period', formData.half_day_period)
    }
    payload.append('reason', formData.reason.trim())
    if (isPastDate) {
      payload.append('past_date_explanation', formData.past_date_explanation.trim())
    }
    if (selectedFile) {
      payload.append('document', selectedFile)
    }
    if (staffId) {
      payload.append('staff', staffId)
    }

    mutation.mutate(payload)
  }

  const isSingleDay = formData.start_date === formData.end_date

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Apply for Staff Leave"
      maxWidth="max-w-2xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {errorMsg && (
          <Alert variant="danger" onClose={() => setErrorMsg('')}>
            {errorMsg}
          </Alert>
        )}

        {/* Leave Type and Academic Year */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
              Leave Classification *
            </label>
            <AppSelect
              value={formData.leave_type}
              onChange={(e) => setFormData((prev) => ({ ...prev, leave_type: e.target.value }))}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring"
              required
            >
              {leaveTypes.map((lt) => (
                <option key={lt.id} value={lt.id}>
                  {lt.name} ({lt.is_paid ? 'Paid' : 'Unpaid'})
                </option>
              ))}
            </AppSelect>

            {/* Selected leave balance pill */}
            {selectedLeaveType && (
              <div className="mt-1.5 flex items-center gap-2 text-xs text-muted-foreground">
                <Badge variant={selectedLeaveType.is_paid ? 'primary' : 'default'}>
                  {selectedLeaveType.is_paid ? 'Paid Leave' : 'Unpaid Leave'}
                </Badge>
                {selectedLeaveType.is_paid && currentBalance && (
                  <span>
                    Balance: <strong className="text-primary">{currentBalance.remaining_balance}</strong> day(s)
                  </span>
                )}
              </div>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
              Academic Policy Year *
            </label>
            <AppSelect
              value={formData.academic_year}
              onChange={(e) => setFormData((prev) => ({ ...prev, academic_year: e.target.value }))}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring"
              required
            >
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>
        </div>

        {/* Date Range */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
              Start Date *
            </label>
            <input
              type="date"
              required
              value={formData.start_date}
              onChange={(e) => {
                const start = e.target.value
                setFormData((prev) => ({
                  ...prev,
                  start_date: start,
                  end_date: prev.end_date < start ? start : prev.end_date,
                  is_half_day: prev.end_date !== start ? false : prev.is_half_day,
                }))
              }}
              className="w-full text-sm rounded-lg border border-border p-2.5 focus:ring-2 focus:ring-ring"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
              End Date *
            </label>
            <input
              type="date"
              required
              min={formData.start_date}
              value={formData.end_date}
              onChange={(e) => {
                const end = e.target.value
                setFormData((prev) => ({
                  ...prev,
                  end_date: end,
                  is_half_day: prev.start_date !== end ? false : prev.is_half_day,
                }))
              }}
              className="w-full text-sm rounded-lg border border-border p-2.5 focus:ring-2 focus:ring-ring"
            />
          </div>
        </div>

        {/* Half Day Option (Only allowed if single day & allowed by leave type) */}
        {selectedLeaveType?.is_half_day_allowed && isSingleDay && (
          <div className="p-3 bg-muted/50 border border-border rounded-lg flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <label className="flex items-center gap-2 cursor-pointer text-sm font-medium text-foreground">
              <input
                type="checkbox"
                checked={formData.is_half_day}
                onChange={(e) => setFormData((prev) => ({ ...prev, is_half_day: e.target.checked }))}
                className="w-4 h-4 rounded text-primary focus:ring-ring"
              />
              <span>Request Half-Day (0.5 day)</span>
            </label>

            {formData.is_half_day && (
              <div className="flex items-center gap-3">
                <label className="flex items-center gap-1.5 text-xs text-foreground cursor-pointer">
                  <input
                    type="radio"
                    name="half_day_period"
                    value="FIRST_HALF"
                    checked={formData.half_day_period === 'FIRST_HALF'}
                    onChange={(e) => setFormData((prev) => ({ ...prev, half_day_period: e.target.value }))}
                    className="text-primary focus:ring-ring"
                  />
                  <span>Morning (1st Half)</span>
                </label>
                <label className="flex items-center gap-1.5 text-xs text-foreground cursor-pointer">
                  <input
                    type="radio"
                    name="half_day_period"
                    value="SECOND_HALF"
                    checked={formData.half_day_period === 'SECOND_HALF'}
                    onChange={(e) => setFormData((prev) => ({ ...prev, half_day_period: e.target.value }))}
                    className="text-primary focus:ring-ring"
                  />
                  <span>Afternoon (2nd Half)</span>
                </label>
              </div>
            )}
          </div>
        )}

        {/* Live Calculation Preview Card */}
        {calculation && (
          <div className="p-3 bg-primary/10/60 border border-primary/30 rounded-lg text-xs space-y-1.5">
            <div className="flex items-center justify-between text-indigo-950 font-semibold">
              <span>Chargeable Working Days:</span>
              <span className="text-sm font-bold text-primary">
                {calculation.chargeable_days} day(s)
              </span>
            </div>
            <div className="text-muted-foreground">
              Total calendar days: {calculation.total_days_in_range} | Eligible working days: {calculation.working_days_count}
            </div>
            {calculation.excluded_dates?.length > 0 && (
              <div className="pt-1 border-t border-primary/30 text-[11px] text-primary">
                Excluded non-working days:
                <ul className="list-disc list-inside mt-0.5 space-y-0.5 text-muted-foreground">
                  {calculation.excluded_dates.map((exc, idx) => (
                    <li key={idx}>
                      {exc.date} ({exc.reason})
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Reason */}
        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
            Reason for Leave *
          </label>
          <textarea
            rows={2}
            required
            value={formData.reason}
            onChange={(e) => setFormData((prev) => ({ ...prev, reason: e.target.value }))}
            placeholder="Please detail the reason for your leave request..."
            className="w-full text-sm rounded-lg border border-border p-2.5 focus:ring-2 focus:ring-ring"
          />
        </div>

        {/* Past Date Explanation (if applicable) */}
        {isPastDate && (
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-amber-900 mb-1">
              Explanation for Past-Dated Application *
            </label>
            <textarea
              rows={2}
              required
              value={formData.past_date_explanation}
              onChange={(e) => setFormData((prev) => ({ ...prev, past_date_explanation: e.target.value }))}
              placeholder="Mandatory: Please explain why this application is submitted after the leave date..."
              className="w-full text-sm rounded-lg border border-amber-300 p-2.5 bg-amber-50/40 text-foreground focus:ring-2 focus:ring-amber-500"
            />
          </div>
        )}

        {/* Supporting Document Upload */}
        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
            Supporting Document {selectedLeaveType?.is_document_required ? '*' : '(Optional)'}
          </label>
          <input
            type="file"
            accept=".pdf,.jpg,.jpeg,.png,.webp,.doc,.docx"
            required={selectedLeaveType?.is_document_required}
            onChange={(e) => setSelectedFile(e.target.files[0] || null)}
            className="w-full text-xs text-muted-foreground file:mr-3 file:py-2 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-primary/10 file:text-primary hover:file:bg-primary/15 cursor-pointer"
          />
          <p className="text-[11px] text-muted-foreground mt-1">
            Supported formats: PDF, JPG, PNG, WEBP, Word DOC/DOCX. Max file size: 5MB.
          </p>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-end gap-3 pt-4 border-t border-border">
          <Button variant="secondary" type="button" onClick={onClose} disabled={mutation.isPending}>
            Cancel
          </Button>
          <Button
            variant="primary"
            type="submit"
            disabled={mutation.isPending || isCalculating || (calculation && calculation.chargeable_days <= 0)}
          >
            {mutation.isPending ? 'Submitting Application...' : 'Submit Leave Application'}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

