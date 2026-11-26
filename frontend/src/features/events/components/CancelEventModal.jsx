import React, { useState } from 'react'

export default function CancelEventModal({ event, onClose, onConfirm, isPending }) {
  const [reason, setReason] = useState('')
  const [error, setError] = useState('')

  if (!event) return null

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!reason.trim()) {
      setError('Cancellation reason is required.')
      return
    }
    setError('')
    onConfirm(event.id, reason.trim())
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs">
      <div className="bg-background rounded-2xl shadow-xl border border-border max-w-md w-full p-6 animate-in fade-in zoom-in-95 duration-100">
        <h3 className="text-lg font-bold text-foreground mb-1 flex items-center gap-2">
          <span className="text-rose-600">⚠️</span> Cancel Event
        </h3>
        <p className="text-xs text-muted-foreground mb-4">
          Cancelling will mark <strong className="text-foreground">"{event.title}"</strong> as cancelled.
          It will remain visible on the calendar greyed out with a Cancelled badge.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Cancellation Reason <span className="text-rose-500">*</span>
            </label>
            <textarea
              rows={3}
              value={reason}
              onChange={(e) => {
                setReason(e.target.value)
                if (error) setError('')
              }}
              placeholder="e.g. Cancelled due to severe weather conditions..."
              className="w-full text-xs p-2.5 rounded-lg border border-border focus:ring-2 focus:ring-rose-500/20 focus:border-rose-500 outline-none transition-all"
            />
            {error && <p className="text-[11px] text-rose-600 mt-1">{error}</p>}
          </div>

          <div className="flex items-center justify-end gap-2 pt-2 border-t border-border">
            <button
              type="button"
              onClick={onClose}
              disabled={isPending}
              className="px-4 py-2 text-xs font-medium text-muted-foreground hover:text-foreground hover:bg-muted rounded-lg transition-colors"
            >
              Back
            </button>
            <button
              type="submit"
              disabled={isPending || !reason.trim()}
              className="px-4 py-2 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-700 disabled:opacity-50 rounded-lg shadow-xs transition-colors"
            >
              {isPending ? 'Cancelling...' : 'Confirm Cancellation'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
