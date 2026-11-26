import React from 'react'

export default function PromotionPreviewModal({
  isOpen,
  onClose,
  onConfirm,
  summary,
  title = "Review & Confirm Promotion",
  isConfirming = false
}) {
  if (!isOpen || !summary) return null

  const canConfirm = summary.can_confirm
  const validationErrors = summary.validation_errors || []

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs">
      <div className="bg-background rounded-2xl shadow-xl border border-border w-full max-w-lg overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="px-6 py-4 border-b border-border flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-foreground">{title}</h3>
            <p className="text-xs text-muted-foreground">Verify placement breakdown before committing to database</p>
          </div>
          <button
            onClick={onClose}
            className="text-muted-foreground hover:text-muted-foreground p-1.5 rounded-lg hover:bg-muted transition"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="p-6 space-y-5">
          {/* Validation Errors banner if any */}
          {validationErrors.length > 0 && (
            <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl space-y-2">
              <div className="flex items-center space-x-2 text-amber-800 font-semibold text-xs">
                <svg className="w-4 h-4 text-amber-600 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                <span>Cannot Confirm Promotion ({validationErrors.length} validation issues):</span>
              </div>
              <ul className="list-disc list-inside text-xs text-amber-700 space-y-1 pl-1">
                {validationErrors.map((err, idx) => (
                  <li key={idx}>{err}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Breakdown Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            <div className="p-3 bg-muted/50 border border-border rounded-xl text-center">
              <span className="text-xs text-muted-foreground font-medium">Total Students</span>
              <p className="text-xl font-bold text-foreground">{summary.total_students}</p>
            </div>
            <div className="p-3 bg-primary/10 border border-primary/30 rounded-xl text-center">
              <span className="text-xs text-primary font-medium">Promoted</span>
              <p className="text-xl font-bold text-primary">{summary.promoted_count}</p>
            </div>
            <div className="p-3 bg-blue-50 border border-blue-200 rounded-xl text-center">
              <span className="text-xs text-blue-700 font-medium">Retained</span>
              <p className="text-xl font-bold text-blue-800">{summary.retained_count}</p>
            </div>
            <div className="p-3 bg-purple-50 border border-purple-200 rounded-xl text-center">
              <span className="text-xs text-purple-700 font-medium">Transferred</span>
              <p className="text-xl font-bold text-purple-800">{summary.transferred_count}</p>
            </div>
            <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl text-center">
              <span className="text-xs text-rose-700 font-medium">Withdrawn</span>
              <p className="text-xl font-bold text-rose-800">{summary.withdrawn_count}</p>
            </div>
            <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-center">
              <span className="text-xs text-amber-700 font-medium">Pending Decision</span>
              <p className="text-xl font-bold text-amber-800">{summary.pending_count}</p>
            </div>
          </div>

          {/* Destination Class Breakdown */}
          {summary.destination_class_breakdown && Object.keys(summary.destination_class_breakdown).length > 0 && (
            <div className="space-y-2">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Destination Cohort Distribution
              </h4>
              <div className="divide-y divide-slate-100 border border-border rounded-xl overflow-hidden bg-muted/50">
                {Object.entries(summary.destination_class_breakdown).map(([cohort, count]) => (
                  <div key={cohort} className="px-3 py-2 flex items-center justify-between text-xs">
                    <span className="text-foreground font-medium">{cohort}</span>
                    <span className="font-bold text-foreground bg-background px-2 py-0.5 rounded-md border border-border shadow-2xs">
                      {count} students
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Irreversibility notice */}
          <div className="p-3 bg-muted border border-border rounded-xl text-xs text-muted-foreground space-y-1">
            <span className="font-semibold text-foreground">Database Impact:</span>
            <p>
              Confirming this promotion will create official enrolments in the destination academic year and transition source enrolments to completed states. All actions are logged to the immutable audit history.
            </p>
          </div>
        </div>

        <div className="px-6 py-4 border-t border-border flex items-center justify-end space-x-2 bg-muted/50">
          <button
            type="button"
            onClick={onClose}
            disabled={isConfirming}
            className="px-4 py-2 text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-muted rounded-xl transition"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={!canConfirm || isConfirming}
            className="px-4 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed rounded-xl shadow-xs transition flex items-center"
          >
            {isConfirming ? (
              <>
                <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
                Confirming Promotions...
              </>
            ) : (
              'Confirm & Enact Promotions'
            )}
          </button>
        </div>
      </div>
    </div>
  )
}
