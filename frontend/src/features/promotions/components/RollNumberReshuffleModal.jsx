import React, { useState } from 'react'
import { promotionsApi } from '../api/promotionsApi'

import AppSelect from '@/components/ui/AppSelect'
export default function RollNumberReshuffleModal({
  isOpen,
  onClose,
  academicClass,
  sections = [],
  destinationYearId,
  onSuccess
}) {
  const [selectedSectionId, setSelectedSectionId] = useState('')
  const [previewData, setPreviewData] = useState(null)
  const [isLoadingPreview, setIsLoadingPreview] = useState(false)
  const [isApplying, setIsApplying] = useState(false)
  const [error, setError] = useState(null)

  if (!isOpen || !academicClass) return null

  const handleFetchPreview = async (secId) => {
    setSelectedSectionId(secId)
    setPreviewData(null)
    setError(null)

    if (!secId) return

    setIsLoadingPreview(true)
    try {
      const data = await promotionsApi.previewRollNumberReshuffle({
        academic_class_id: academicClass.id,
        section_id: secId,
        academic_year_id: destinationYearId,
      })
      setPreviewData(data)
    } catch (err) {
      const msg = err.response?.data?.detail || err.message
      setError(msg)
    } finally {
      setIsLoadingPreview(false)
    }
  }

  const handleConfirmReshuffle = async () => {
    if (!selectedSectionId) return
    setIsApplying(true)
    setError(null)
    try {
      const result = await promotionsApi.confirmRollNumberReshuffle({
        academic_class_id: academicClass.id,
        section_id: selectedSectionId,
        academic_year_id: destinationYearId,
      })
      onSuccess(result)
      onClose()
    } catch (err) {
      const msg = err.response?.data?.detail || err.message
      setError(msg)
    } finally {
      setIsApplying(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs">
      <div className="bg-background rounded-2xl shadow-xl border border-border w-full max-w-2xl max-h-[90vh] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="px-6 py-4 border-b border-border flex items-center justify-between shrink-0">
          <div>
            <h3 className="text-lg font-bold text-foreground">Optional Roll Number Reshuffle</h3>
            <p className="text-xs text-muted-foreground">
              {academicClass.class_grade_name || academicClass.name || 'Selected Class'} — Assign sequential roll numbers (1..N)
            </p>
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

        <div className="p-6 overflow-y-auto space-y-4 flex-1">
          {error && (
            <div className="p-3 bg-destructive/10 border border-destructive/30 rounded-xl text-xs text-destructive">
              {error}
            </div>
          )}

          <div className="p-3 bg-primary/10 border border-primary/30 rounded-xl text-xs text-primary space-y-1">
            <span className="font-semibold">Reshuffle Rules:</span>
            <p>
              Sort order adheres to your school's configuration (Last Name or First Name alphabetical, with admission number tiebreaker). Roll numbers are never reshuffled automatically; this manual preview confirms all changes before updating.
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Select Section Cohort <span className="text-destructive">*</span>
            </label>
            <AppSelect
              value={selectedSectionId}
              onChange={(e) => handleFetchPreview(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            >
              <option value="">Choose a section...</option>
              {sections.map((sec) => (
                <option key={sec.id} value={sec.id}>
                  Section {sec.name}
                </option>
              ))}
            </AppSelect>
          </div>

          {isLoadingPreview && (
            <div className="py-12 text-center">
              <div className="animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mx-auto mb-2" />
              <p className="text-xs text-muted-foreground">Calculating proposed roll numbers...</p>
            </div>
          )}

          {previewData && (
            <div className="space-y-3">
              <div className="flex items-center justify-between text-xs px-1">
                <span className="text-muted-foreground font-medium">
                  Total Students: <strong className="text-foreground">{previewData.total_students}</strong>
                </span>
                <span className="text-amber-700 font-medium bg-amber-50 px-2 py-0.5 rounded-md border border-amber-200">
                  {previewData.changed_count} student(s) will receive new numbers
                </span>
              </div>

              <div className="border border-border rounded-xl overflow-hidden shadow-2xs">
                <table className="min-w-full divide-y divide-slate-200 text-xs text-left">
                  <thead className="bg-muted/50 text-foreground font-semibold">
                    <tr>
                      <th className="px-3 py-2">Student Name</th>
                      <th className="px-3 py-2">Admission No</th>
                      <th className="px-3 py-2 text-center">Current Roll No</th>
                      <th className="px-3 py-2 text-center">Proposed Roll No</th>
                      <th className="px-3 py-2 text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-background">
                    {previewData.preview?.map((row) => (
                      <tr key={row.enrolment_id} className={row.changed ? 'bg-amber-50/40' : ''}>
                        <td className="px-3 py-2 font-medium text-foreground">{row.student_name}</td>
                        <td className="px-3 py-2 font-mono text-muted-foreground">{row.admission_number}</td>
                        <td className="px-3 py-2 text-center text-muted-foreground">{row.current_roll_number || '—'}</td>
                        <td className="px-3 py-2 text-center font-bold text-primary">{row.proposed_roll_number}</td>
                        <td className="px-3 py-2 text-right">
                          {row.changed ? (
                            <span className="inline-block px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-100 text-amber-800">
                              Updated
                            </span>
                          ) : (
                            <span className="inline-block px-2 py-0.5 rounded text-[10px] font-medium bg-muted text-muted-foreground">
                              Unchanged
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                    {previewData.preview?.length === 0 && (
                      <tr>
                        <td colSpan={5} className="py-6 text-center text-muted-foreground">
                          No active student enrolments found in this section.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        <div className="px-6 py-4 border-t border-border flex items-center justify-end space-x-2 bg-muted/50 shrink-0">
          <button
            type="button"
            onClick={onClose}
            disabled={isApplying}
            className="px-4 py-2 text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-muted rounded-xl transition"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleConfirmReshuffle}
            disabled={!previewData || previewData.total_students === 0 || isApplying}
            className="px-4 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed rounded-xl shadow-xs transition flex items-center"
          >
            {isApplying ? (
              <>
                <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
                Applying Reshuffle...
              </>
            ) : (
              'Apply Roll Number Reshuffle'
            )}
          </button>
        </div>
      </div>
    </div>
  )
}
