import React, { useState } from 'react'

import AppSelect from '@/components/ui/AppSelect'
export default function MarkLostDamagedModal({
  isOpen,
  onClose,
  onSubmit,
  copies = [],
}) {
  const [copyId, setCopyId] = useState('')
  const [incidentType, setIncidentType] = useState('DAMAGED')
  const [reason, setReason] = useState('')
  const [compensation, setCompensation] = useState('')
  const [notes, setNotes] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (!isOpen) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!copyId) {
      setError('Please select an affected physical copy.')
      return
    }

    setIsSubmitting(true)
    setError('')
    try {
      await onSubmit({
        copy_id: copyId,
        incident_type: incidentType,
        reason,
        replacement_or_compensation_details: compensation,
        notes,
      })
      onClose()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to record copy incident.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-xl max-w-md w-full p-6 shadow-xl border border-border space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-bold text-foreground">Record Lost or Damaged Book Copy</h3>
          <button onClick={onClose} className="text-muted-foreground hover:text-muted-foreground text-lg">&times;</button>
        </div>

        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Select Physical Copy *</label>
            <AppSelect
              value={copyId}
              onChange={(e) => setCopyId(e.target.value)}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              required
            >
              <option value="">Select Copy (Accession No)...</option>
              {copies.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.accession_number} — {c.book_title} ({c.status})
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Incident Type *</label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setIncidentType('DAMAGED')}
                className={`py-2 text-xs font-bold rounded-xl border transition ${
                  incidentType === 'DAMAGED'
                    ? 'border-orange-500 bg-orange-50 text-orange-700'
                    : 'border-border bg-muted/50 text-muted-foreground'
                }`}
              >
                Damaged Copy
              </button>
              <button
                type="button"
                onClick={() => setIncidentType('LOST')}
                className={`py-2 text-xs font-bold rounded-xl border transition ${
                  incidentType === 'LOST'
                    ? 'border-rose-500 bg-rose-50 text-rose-700'
                    : 'border-border bg-muted/50 text-muted-foreground'
                }`}
              >
                Lost Copy
              </button>
            </div>
          </div>

          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Reason / Description</label>
            <textarea
              rows={2}
              placeholder="e.g. Torn pages, water damage, misplaced during campus transit..."
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
            />
          </div>

          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Compensation / Replacement Plan</label>
            <input
              type="text"
              placeholder="e.g. Borrower agreed to purchase replacement title..."
              value={compensation}
              onChange={(e) => setCompensation(e.target.value)}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
            />
          </div>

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
              className="px-5 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-xl text-xs font-bold shadow-xs disabled:opacity-50"
            >
              {isSubmitting ? 'Recording...' : 'Record Incident'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
