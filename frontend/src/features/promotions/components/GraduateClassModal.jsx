import { useState, useEffect } from 'react'
import { promotionsApi } from '../api/promotionsApi'

export default function GraduateClassModal({ isOpen, onClose, cls, transition, onSuccess }) {
  const [batchName, setBatchName] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')

  useEffect(() => {
    if (cls && transition) {
      setBatchName(`${cls.class_name} - Class of ${transition.source_academic_year_name || ''}`.trim())
      setErrorMsg('')
    }
  }, [cls, transition])

  if (!isOpen || !cls) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorMsg('')
    try {
      setIsSubmitting(true)
      const res = await promotionsApi.graduateClass(
        {
          academic_class_id: cls.academic_class_id,
          batch_name: batchName.trim(),
        },
        transition?.id
      )
      if (onSuccess) onSuccess(res)
      onClose()
    } catch (err) {
      setErrorMsg(
        err.response?.data?.detail ||
          err.response?.data?.[0] ||
          err.message ||
          'Failed to graduate class to alumni.'
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
      <div className="bg-background rounded-2xl shadow-2xl max-w-lg w-full overflow-hidden border border-border">
        {/* Header */}
        <div className="px-6 py-4 border-b border-border flex items-center justify-between bg-muted/50">
          <div className="flex items-center gap-2">
            <span className="text-xl">🎓</span>
            <h3 className="text-base font-bold text-foreground">Graduation (Alumni)</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-muted-foreground hover:text-muted-foreground p-1.5 rounded-lg hover:bg-muted/50 transition"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4 text-xs">
          {errorMsg && (
            <div className="p-3 bg-destructive/10 border border-destructive/30 text-destructive rounded-xl">
              {errorMsg}
            </div>
          )}

          {/* Class Summary */}
          <div className="bg-primary/10/70 border border-primary/30 p-4 rounded-xl text-emerald-950 space-y-2">
            <div className="font-bold text-sm text-emerald-900">
              Graduating: {cls.class_name}
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs text-primary">
              <div>
                <span className="text-primary block text-[11px]">Academic Year</span>
                <span className="font-semibold">{transition?.source_academic_year_name}</span>
              </div>
              <div>
                <span className="text-primary block text-[11px]">Total Students</span>
                <span className="font-semibold">{cls.total_students} Students</span>
              </div>
            </div>
            <p className="text-[11px] text-primary pt-1 border-t border-primary/30/60 leading-relaxed">
              All students in this graduating class will have their enrolments marked as <strong>Completed</strong>, their student status transitioned to <strong>Left</strong>, and will automatically be registered as formal <strong>Alumni</strong>.
            </p>
          </div>

          <div>
            <label className="block font-semibold text-foreground mb-1">
              Alumni Cohort Batch Name *
            </label>
            <input
              type="text"
              required
              value={batchName}
              onChange={(e) => setBatchName(e.target.value)}
              placeholder="e.g. Class of 2026 or Class 12 (2025-2026)"
              className="w-full rounded-xl border-border text-xs focus:border-emerald-500 focus:ring-emerald-500"
            />
            <p className="text-[11px] text-muted-foreground mt-1">
              This batch cohort will automatically appear under <strong>/alumni</strong>.
            </p>
          </div>

          {/* Action Buttons */}
          <div className="flex justify-end gap-2 pt-3 border-t border-border">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 border border-border text-foreground font-medium rounded-xl hover:bg-muted/50 transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting || cls.total_students === 0}
              className="px-5 py-2 bg-primary text-white font-semibold rounded-xl hover:bg-emerald-700 shadow-xs transition disabled:opacity-50"
            >
              {isSubmitting ? 'Graduating & Creating Alumni...' : `Confirm Graduation (${cls.total_students})`}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
