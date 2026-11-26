import React, { useState } from 'react'

export default function DeleteNoticeModal({ notice, isOpen, onClose, onConfirm }) {
  const [isDeleting, setIsDeleting] = useState(false)
  const [error, setError] = useState(null)

  if (!isOpen || !notice) return null

  const handleDelete = async () => {
    try {
      setIsDeleting(true)
      setError(null)
      await onConfirm(notice.id)
      onClose()
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || 'Failed to delete notice.')
    } finally {
      setIsDeleting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-2xl max-w-md w-full p-6 shadow-xl border border-border space-y-4">
        <div className="w-12 h-12 rounded-full bg-destructive/10 text-destructive flex items-center justify-center mx-auto">
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
          </svg>
        </div>

        <div className="text-center space-y-2">
          <h3 className="text-lg font-bold text-foreground">Delete Notice</h3>
          <p className="text-sm font-semibold text-destructive bg-destructive/10 py-1.5 px-3 rounded-lg">
            This will permanently delete the notice.
          </p>
          <p className="text-xs text-muted-foreground">
            Are you sure you want to delete <span className="font-semibold text-foreground">"{notice.title}"</span>? All attached files will be removed from storage and this action cannot be undone.
          </p>
        </div>

        {error && (
          <div className="p-3 bg-destructive/10 border border-destructive/30 rounded-xl text-xs text-destructive">
            {error}
          </div>
        )}

        <div className="flex items-center space-x-3 pt-2">
          <button
            type="button"
            onClick={onClose}
            disabled={isDeleting}
            className="flex-1 px-4 py-2.5 text-xs font-semibold text-foreground bg-muted hover:bg-muted rounded-xl transition disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleDelete}
            disabled={isDeleting}
            className="flex-1 px-4 py-2.5 text-xs font-semibold text-white bg-red-600 hover:bg-red-700 rounded-xl shadow-xs transition disabled:opacity-50"
          >
            {isDeleting ? 'Deleting...' : 'Delete Permanently'}
          </button>
        </div>
      </div>
    </div>
  )
}
