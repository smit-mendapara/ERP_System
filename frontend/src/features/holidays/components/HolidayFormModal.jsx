import { useState, useEffect } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import holidaysApi from '../api/holidaysApi'
import Modal from '@/components/ui/AppModal'
import Button from '@/components/ui/AppButton'
import Alert from '@/components/ui/AppAlert'

import AppSelect from '@/components/ui/AppSelect'
export default function HolidayFormModal({
  isOpen,
  onClose,
  holiday = null,
  academicYears = [],
  categories = [],
  defaultYearId = '',
}) {
  const queryClient = useQueryClient()
  const isEditing = Boolean(holiday?.id)

  const [formData, setFormData] = useState({
    name: '',
    category: '',
    academic_year: '',
    start_date: '',
    end_date: '',
    description: '',
    is_active: true,
    is_single_day: true,
  })

  const [conflictWarning, setConflictWarning] = useState(null)
  const [confirmConflict, setConfirmConflict] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')

  useEffect(() => {
    if (holiday) {
      const isSingle = holiday.start_date === holiday.end_date
      setFormData({
        name: holiday.name || '',
        category: holiday.category || holiday.category_id || '',
        academic_year: holiday.academic_year || holiday.academic_year_id || defaultYearId,
        start_date: holiday.start_date || '',
        end_date: holiday.end_date || holiday.start_date || '',
        description: holiday.description || '',
        is_active: holiday.is_active ?? true,
        is_single_day: isSingle,
      })
    } else {
      const today = new Date().toISOString().split('T')[0]
      setFormData({
        name: '',
        category: categories[0]?.id || '',
        academic_year: defaultYearId || academicYears.find((y) => y.is_active)?.id || academicYears[0]?.id || '',
        start_date: today,
        end_date: today,
        description: '',
        is_active: true,
        is_single_day: true,
      })
    }
    setConflictWarning(null)
    setConfirmConflict(false)
    setErrorMsg('')
  }, [holiday, isOpen, defaultYearId, academicYears, categories])

  const mutation = useMutation({
    mutationFn: (payload) => {
      if (isEditing) {
        return holidaysApi.updateHoliday(holiday.id, payload)
      }
      return holidaysApi.createHoliday(payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['holidays'])
      queryClient.invalidateQueries(['holiday-calendar'])
      onClose()
    },
    onError: (err) => {
      const errData = err.response?.data
      if (errData?.attendance_conflict) {
        setConflictWarning(errData.conflict_info)
        setErrorMsg(errData.detail || 'Attendance records exist on these dates.')
      } else if (typeof errData === 'object') {
        const messages = Object.values(errData).flat()
        setErrorMsg(messages.join(' '))
      } else {
        setErrorMsg(err.message || 'Failed to save holiday.')
      }
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setErrorMsg('')

    const payload = {
      name: formData.name.trim(),
      category: formData.category,
      academic_year: formData.academic_year,
      start_date: formData.start_date,
      end_date: formData.is_single_day ? formData.start_date : formData.end_date,
      description: formData.description.trim(),
      is_active: formData.is_active,
      confirm_attendance_conflict: confirmConflict,
    }

    mutation.mutate(payload)
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEditing ? 'Edit Holiday' : 'Add New Holiday'}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {errorMsg && (
          <Alert variant="danger" onClose={() => setErrorMsg('')}>
            {errorMsg}
          </Alert>
        )}

        {/* Attendance Conflict Notice */}
        {conflictWarning && (
          <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl space-y-3">
            <div className="flex items-start gap-2.5">
              <svg className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
              <div className="text-sm text-amber-900">
                <p className="font-semibold">Existing Attendance Conflict Detected</p>
                <p className="text-xs text-amber-800 mt-0.5">
                  Attendance records exist on {conflictWarning.affected_dates.length} date(s):{' '}
                  <strong>{conflictWarning.student_attendance_count}</strong> student record(s) and{' '}
                  <strong>{conflictWarning.staff_attendance_count}</strong> staff record(s).
                </p>
                <p className="text-xs text-amber-700 mt-1 italic">
                  Note: Existing attendance records will be preserved permanently and will not be deleted.
                </p>
              </div>
            </div>

            <label className="flex items-center gap-2 cursor-pointer font-medium text-xs text-amber-950 pt-1">
              <input
                type="checkbox"
                checked={confirmConflict}
                onChange={(e) => setConfirmConflict(e.target.checked)}
                className="w-4 h-4 rounded text-primary focus:ring-ring"
              />
              I acknowledge the conflict and confirm saving this holiday.
            </label>
          </div>
        )}

        {/* Holiday Name */}
        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
            Holiday Name *
          </label>
          <input
            type="text"
            required
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="e.g. Independence Day, Winter Break..."
            className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
          />
        </div>

        {/* Category & Academic Year */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
              Holiday Category *
            </label>
            <AppSelect
              required
              value={formData.category}
              onChange={(e) => setFormData({ ...formData, category: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            >
              <option value="">— Select Category —</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
              Academic Year *
            </label>
            <AppSelect
              required
              value={formData.academic_year}
              onChange={(e) => setFormData({ ...formData, academic_year: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            >
              <option value="">— Select Academic Year —</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>
        </div>

        {/* Single-Day Toggle */}
        <div className="flex items-center gap-2 pt-1">
          <input
            type="checkbox"
            id="singleDayCheckbox"
            checked={formData.is_single_day}
            onChange={(e) => {
              const isSingle = e.target.checked
              setFormData({
                ...formData,
                is_single_day: isSingle,
                end_date: isSingle ? formData.start_date : formData.end_date,
              })
            }}
            className="w-4 h-4 rounded text-primary focus:ring-ring"
          />
          <label htmlFor="singleDayCheckbox" className="text-xs font-medium text-foreground cursor-pointer">
            Single-day holiday (Start and end dates are identical)
          </label>
        </div>

        {/* Date Controls */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
              {formData.is_single_day ? 'Holiday Date *' : 'Start Date *'}
            </label>
            <input
              type="date"
              required
              value={formData.start_date}
              onChange={(e) => {
                const newStart = e.target.value
                setFormData({
                  ...formData,
                  start_date: newStart,
                  end_date: formData.is_single_day ? newStart : (formData.end_date < newStart ? newStart : formData.end_date),
                })
              }}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            />
          </div>

          {!formData.is_single_day && (
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
                End Date *
              </label>
              <input
                type="date"
                required
                min={formData.start_date}
                value={formData.end_date}
                onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
                className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
              />
            </div>
          )}
        </div>

        {/* Description */}
        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-foreground mb-1">
            Description / Administrative Notes
          </label>
          <textarea
            rows={2}
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            placeholder="Optional context, celebration details, or staff instructions..."
            className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
          />
        </div>

        {/* Active Toggle */}
        <div className="flex items-center gap-2 pt-1">
          <input
            type="checkbox"
            id="activeCheckbox"
            checked={formData.is_active}
            onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
            className="w-4 h-4 rounded text-primary focus:ring-ring"
          />
          <label htmlFor="activeCheckbox" className="text-xs font-medium text-foreground cursor-pointer">
            Active status (Inactive holidays do not block attendance or display on calendars)
          </label>
        </div>

        {/* Buttons */}
        <div className="flex justify-end gap-3 pt-3 border-t border-border">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={mutation.isPending}>
            {mutation.isPending ? 'Saving...' : isEditing ? 'Update Holiday' : 'Create Holiday'}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

