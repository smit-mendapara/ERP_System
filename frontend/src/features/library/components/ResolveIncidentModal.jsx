import React, { useState } from 'react'

import AppSelect from '@/components/ui/AppSelect'
export default function ResolveIncidentModal({
  isOpen,
  onClose,
  onSubmit,
  incident,
}) {
  const [resolutionType, setResolutionType] = useState('REPAIRED')
  const [resolutionNotes, setResolutionNotes] = useState('')
  const [restoreToAvailable, setRestoreToAvailable] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (!isOpen || !incident) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    setIsSubmitting(true)
    setError('')
    try {
      await onSubmit({
        incident_id: incident.id,
        resolution_type: resolutionType,
        resolution_notes: resolutionNotes,
        restore_copy_to_available: restoreToAvailable,
      })
      onClose()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to resolve incident.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-xl max-w-md w-full p-6 shadow-xl border border-border space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-bold text-foreground">Resolve Incident</h3>
          <button onClick={onClose} className="text-muted-foreground hover:text-muted-foreground text-lg">&times;</button>
        </div>

        <div className="p-3 bg-muted/50 border border-border rounded-xl text-xs space-y-1">
          <p className="font-semibold text-foreground">{incident.book_title}</p>
          <p className="text-muted-foreground font-mono">Accession: {incident.accession_number} • {incident.incident_type}</p>
        </div>

        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Resolution Action *</label>
            <AppSelect
              value={resolutionType}
              onChange={(e) => setResolutionType(e.target.value)}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
            >
              <option value="REPAIRED">Repaired / Restored to Library</option>
              <option value="RECOVERED">Recovered Lost Copy</option>
              <option value="REPLACED">Replaced by Borrower / Donor</option>
              <option value="WRITTEN_OFF">Written Off Decommissioned</option>
            </AppSelect>
          </div>

          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Resolution Remarks</label>
            <textarea
              rows={2}
              placeholder="Details on inspection, repairs, or replacement..."
              value={resolutionNotes}
              onChange={(e) => setResolutionNotes(e.target.value)}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
            />
          </div>

          <label className="flex items-center space-x-2 text-xs text-foreground font-semibold cursor-pointer">
            <input
              type="checkbox"
              checked={restoreToAvailable}
              onChange={(e) => setRestoreToAvailable(e.target.checked)}
              className="rounded-sm text-primary h-4 w-4"
            />
            <span>Restore physical copy status back to Available</span>
          </label>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 bg-muted hover:bg-muted text-foreground rounded-xl text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="px-5 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-bold shadow-xs disabled:opacity-50"
            >
              {isSubmitting ? 'Resolving...' : 'Confirm Resolution'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
