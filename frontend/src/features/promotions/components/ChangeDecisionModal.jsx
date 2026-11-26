import React, { useState, useEffect } from 'react'
import { promotionsApi } from '../api/promotionsApi'

import AppSelect from '@/components/ui/AppSelect'
export default function ChangeDecisionModal({
  isOpen,
  onClose,
  decisionRecord,
  destinationClasses = [],
  destinationYearId,
  onSuccess
}) {
  const [newDecision, setNewDecision] = useState('')
  const [destinationClassId, setDestinationClassId] = useState('')
  const [destinationSectionId, setDestinationSectionId] = useState('')
  const [sections, setSections] = useState([])
  const [reason, setReason] = useState('')
  const [error, setError] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isLoadingSections, setIsLoadingSections] = useState(false)

  useEffect(() => {
    if (decisionRecord) {
      setNewDecision(decisionRecord.decision)
      setDestinationClassId(decisionRecord.destination_class || '')
      setDestinationSectionId(decisionRecord.destination_section || '')
      setReason('')
      setError(null)
    }
  }, [decisionRecord])

  // Load sections when destination class changes
  useEffect(() => {
    if (destinationClassId) {
      setIsLoadingSections(true)
      promotionsApi.getSections(destinationClassId)
        .then((data) => {
          setSections(data)
          if (!data.some((s) => s.id === destinationSectionId)) {
            setDestinationSectionId(data[0]?.id || '')
          }
        })
        .catch((err) => {
          console.error('Failed to load sections', err)
          setSections([])
        })
        .finally(() => setIsLoadingSections(false))
    } else {
      setSections([])
      setDestinationSectionId('')
    }
  }, [destinationClassId])

  if (!isOpen || !decisionRecord) return null

  const isPlacementRequired = newDecision === 'PROMOTED' || newDecision === 'RETAINED'

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)

    if (!reason.trim()) {
      setError('A detailed justification reason is mandatory for altering a finalized decision.')
      return
    }

    if (isPlacementRequired) {
      if (!destinationClassId) {
        setError('Please select a destination class.')
        return
      }
      if (!destinationSectionId) {
        setError('Please select a destination section.')
        return
      }
    }

    setIsSubmitting(true)
    try {
      await onSuccess(decisionRecord.id, {
        new_decision: newDecision,
        destination_class_id: isPlacementRequired ? destinationClassId : null,
        destination_section_id: isPlacementRequired ? destinationSectionId : null,
        reason: reason.trim(),
      })
      onClose()
    } catch (err) {
      const msg = err.response?.data?.reason || err.response?.data?.detail || err.response?.data?.non_field_errors || err.message
      setError(typeof msg === 'object' ? JSON.stringify(msg) : msg)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs">
      <div className="bg-background rounded-2xl shadow-xl border border-border w-full max-w-lg overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="px-6 py-4 border-b border-border flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-foreground">Change Promotion Decision</h3>
            <p className="text-xs text-muted-foreground">Post-promotion modification for finalized student placement</p>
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

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="p-3 bg-destructive/10 border border-destructive/30 rounded-xl text-xs text-destructive">
              {error}
            </div>
          )}

          {/* Student Profile Snapshot */}
          <div className="p-3.5 bg-muted/50 border border-border rounded-xl flex items-center justify-between text-xs">
            <div>
              <p className="font-bold text-foreground text-sm">{decisionRecord.student_name}</p>
              <p className="text-muted-foreground">Admission No: <span className="font-mono">{decisionRecord.admission_number}</span></p>
            </div>
            <div className="text-right">
              <span className="text-muted-foreground block">Current Outcome:</span>
              <span className="inline-block px-2 py-0.5 rounded-full font-semibold text-[11px] bg-muted text-foreground">
                {decisionRecord.decision}
              </span>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              New Placement Decision <span className="text-destructive">*</span>
            </label>
            <AppSelect
              value={newDecision}
              onChange={(e) => setNewDecision(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
              required
            >
              <option value="PROMOTED">Promoted (Advances to Next Class)</option>
              <option value="RETAINED">Retained (Repeats Current Class)</option>
              <option value="TRANSFERRED_OUT">Transferred Out (Leaving School)</option>
              <option value="WITHDRAWN">Withdrawn (Discontinuing Studies)</option>
              <option value="GRADUATED">Graduation (Alumni)</option>
            </AppSelect>
          </div>

          {isPlacementRequired && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">
                  Destination Class <span className="text-destructive">*</span>
                </label>
                <AppSelect
                  value={destinationClassId}
                  onChange={(e) => setDestinationClassId(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
                  required
                >
                  <option value="">Select Class...</option>
                  {destinationClasses.map((cls) => (
                    <option key={cls.id} value={cls.id}>
                      {cls.class_grade_name || cls.name || `Class ${cls.id.slice(0, 4)}`}
                    </option>
                  ))}
                </AppSelect>
              </div>

              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">
                  Destination Section <span className="text-destructive">*</span>
                </label>
                <AppSelect
                  value={destinationSectionId}
                  onChange={(e) => setDestinationSectionId(e.target.value)}
                  disabled={!destinationClassId || isLoadingSections}
                  className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition disabled:opacity-50"
                  required
                >
                  <option value="">{isLoadingSections ? 'Loading...' : 'Select Section...'}</option>
                  {sections.map((sec) => (
                    <option key={sec.id} value={sec.id}>
                      Section {sec.name}
                    </option>
                  ))}
                </AppSelect>
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Mandatory Justification Reason <span className="text-destructive">*</span>
            </label>
            <textarea
              rows={3}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="State the administrative reason for altering this finalized promotion decision (e.g. Parental transfer request, re-examination result, etc.)..."
              className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
              required
            />
          </div>

          <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-800 space-y-1">
            <span className="font-semibold">Audit Notice:</span>
            <p>
              This change will adjust the student's destination enrolment in the database and append a permanent, immutable record to the Promotion Decision History audit trail.
            </p>
          </div>

          <div className="pt-2 flex items-center justify-end space-x-2">
            <button
              type="button"
              onClick={onClose}
              disabled={isSubmitting}
              className="px-4 py-2 text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-muted rounded-xl transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="px-4 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 disabled:opacity-50 rounded-xl shadow-xs transition flex items-center"
            >
              {isSubmitting ? (
                <>
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                  </svg>
                  Saving Change...
                </>
              ) : (
                'Save & Log Decision Change'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
