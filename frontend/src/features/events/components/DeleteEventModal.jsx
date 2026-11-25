import React from 'react'

export default function DeleteEventModal({ event, onClose, onConfirm, isPending }) {
  if (!event) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 max-w-md w-full p-6 animate-in fade-in zoom-in-95 duration-100">
        <h3 className="text-lg font-bold text-slate-900 mb-1 flex items-center gap-2">
          <span className="text-rose-600">🗑️</span> Delete Event
        </h3>
        <p className="text-xs text-slate-500 mb-4">
          This will permanently delete <strong className="text-slate-700">"{event.title}"</strong> and all attached files.
          An immutable audit log will be preserved. This action cannot be undone.
        </p>

        <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
          <button
            type="button"
            onClick={onClose}
            disabled={isPending}
            className="px-4 py-2 text-xs font-medium text-slate-600 hover:text-slate-800 hover:bg-slate-100 rounded-lg transition-colors"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={() => onConfirm(event.id)}
            disabled={isPending}
            className="px-4 py-2 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-700 disabled:opacity-50 rounded-lg shadow-xs transition-colors"
          >
            {isPending ? 'Deleting...' : 'Permanently Delete'}
          </button>
        </div>
      </div>
    </div>
  )
}
