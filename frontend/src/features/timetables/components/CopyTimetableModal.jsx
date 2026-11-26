import { useState, useEffect } from 'react'
import { timetablesApi } from '../api/timetablesApi'

import AppSelect from '@/components/ui/AppSelect'
export default function CopyTimetableModal({
  isOpen,
  onClose,
  sourceSectionId,
  sourceSectionName,
  academicYears = [],
  onSuccess,
}) {
  const [targetYearId, setTargetYearId] = useState('')
  const [targetClasses, setTargetClasses] = useState([])
  const [targetClassId, setTargetClassId] = useState('')
  const [targetSections, setTargetSections] = useState([])
  const [targetSectionId, setTargetSectionId] = useState('')

  const [previewData, setPreviewData] = useState(null)
  const [selectedItems, setSelectedItems] = useState({})
  const [overwrite, setOverwrite] = useState(false)
  const [loadingPreview, setLoadingPreview] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState(null)

  useEffect(() => {
    if (academicYears.length > 0) {
      const active = academicYears.find((y) => y.is_active) || academicYears[0]
      setTargetYearId(active.id)
    }
  }, [academicYears])

  useEffect(() => {
    if (!targetYearId) return
    loadClasses(targetYearId)
  }, [targetYearId])

  const loadClasses = async (yearId) => {
    try {
      const res = await timetablesApi.getAcademicClasses(yearId)
      const list = Array.isArray(res) ? res : (res?.data?.results || res?.data || [])
      setTargetClasses(list)
      if (list.length > 0) setTargetClassId(list[0].id)
      else setTargetClassId('')
    } catch (err) {
      console.error(err)
    }
  }

  useEffect(() => {
    if (!targetClassId) {
      setTargetSections([])
      setTargetSectionId('')
      return
    }
    loadSections(targetClassId)
  }, [targetClassId])

  const loadSections = async (classId) => {
    try {
      const res = await timetablesApi.getSections(classId)
      const list = Array.isArray(res) ? res : (res?.data?.results || res?.data || [])
      const filtered = list.filter((s) => s.id !== sourceSectionId)
      setTargetSections(filtered)
      if (filtered.length > 0) setTargetSectionId(filtered[0].id)
      else setTargetSectionId('')
    } catch (err) {
      console.error(err)
    }
  }

  const handlePreview = async () => {
    if (!sourceSectionId || !targetSectionId) return
    setLoadingPreview(true)
    setErrorMessage(null)
    setPreviewData(null)
    setSelectedItems({})

    try {
      const res = await timetablesApi.previewCopyTimetable({
        source_section_id: sourceSectionId,
        target_section_id: targetSectionId,
      })
      const data = res.data || res
      setPreviewData(data)

      const preselected = {}
      ;(data.preview_items || []).forEach((item, index) => {
        if (item.can_copy) {
          preselected[index] = true
        }
      })
      setSelectedItems(preselected)
    } catch (err) {
      setErrorMessage(err.response?.data?.error || 'Failed to generate timetable preview.')
    } finally {
      setLoadingPreview(false)
    }
  }

  const toggleSelect = (index) => {
    setSelectedItems((prev) => ({
      ...prev,
      [index]: !prev[index],
    }))
  }

  const handleConfirm = async () => {
    if (!previewData || !targetSectionId) return
    setSubmitting(true)
    setErrorMessage(null)

    const itemsToApply = previewData.preview_items
      .filter((_, idx) => selectedItems[idx])
      .map((item) => ({
        day_of_week: item.day_of_week,
        target_period_id: item.target_period_id,
        subject_id: item.subject_id,
        target_teacher_id: item.target_teacher_id,
        target_room_id: item.target_room_id || null,
      }))

    try {
      await timetablesApi.confirmCopyTimetable({
        target_section_id: targetSectionId,
        selected_items: itemsToApply,
        overwrite: overwrite,
      })
      if (onSuccess) onSuccess()
    } catch (err) {
      const errObj = err.response?.data?.error
      if (typeof errObj === 'object') {
        const errorList = Object.entries(errObj).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`)
        setErrorMessage(errorList.join(' | '))
      } else {
        setErrorMessage(errObj || 'Failed to copy timetable entries.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (!isOpen) return null

  const getStatusBadge = (status, msg) => {
    switch (status) {
      case 'VALID':
        return (
          <span className="text-[11px] font-semibold text-primary bg-primary/10 px-2 py-0.5 rounded-md border border-primary/30">
            Ready
          </span>
        )
      case 'OVERWRITE':
        return (
          <span className="text-[11px] font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-md border border-amber-200">
            Overwrite
          </span>
        )
      case 'TEACHER_CONFLICT':
      case 'ROOM_CONFLICT':
      case 'NO_ASSIGNED_TEACHER':
      case 'PERIOD_MISMATCH':
      default:
        return (
          <span className="text-[11px] font-semibold text-destructive bg-destructive/10 px-2 py-0.5 rounded-md border border-destructive/30" title={msg}>
            {status.replace(/_/g, ' ')}
          </span>
        )
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4 overflow-y-auto">
      <div className="bg-background rounded-xl shadow-xl border border-border max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-border flex items-center justify-between bg-muted/50 shrink-0">
          <div>
            <h3 className="text-lg font-bold text-foreground">Copy Timetable</h3>
            <p className="text-xs text-muted-foreground mt-0.5">
              Source: <strong className="text-foreground">{sourceSectionName}</strong>
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-muted-foreground hover:text-muted-foreground p-1.5 rounded-lg hover:bg-muted/50 transition cursor-pointer"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-5 overflow-y-auto grow">
          {errorMessage && (
            <div className="p-3.5 bg-destructive/10 border border-destructive/30 rounded-xl text-xs font-semibold text-destructive">
              {errorMessage}
            </div>
          )}

          {/* Target Section Selectors */}
          <div className="bg-muted/50 p-4 rounded-xl border border-border space-y-3">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Select Target Destination
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                  Target Academic Year
                </label>
                <AppSelect
                  value={targetYearId}
                  onChange={(e) => setTargetYearId(e.target.value)}
                  className="w-full text-sm rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
                >
                  {academicYears.map((y) => (
                    <option key={y.id} value={y.id}>
                      {y.name} {y.is_active ? '(Active)' : ''}
                    </option>
                  ))}
                </AppSelect>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                  Target Class
                </label>
                <AppSelect
                  value={targetClassId}
                  onChange={(e) => setTargetClassId(e.target.value)}
                  className="w-full text-sm rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
                >
                  {targetClasses.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.class_grade_name || c.name}
                    </option>
                  ))}
                </AppSelect>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                  Target Section
                </label>
                <AppSelect
                  value={targetSectionId}
                  onChange={(e) => setTargetSectionId(e.target.value)}
                  disabled={targetSections.length === 0}
                  className="w-full text-sm rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden disabled:bg-muted"
                >
                  {targetSections.length === 0 && <option value="">No eligible sections</option>}
                  {targetSections.map((s) => (
                    <option key={s.id} value={s.id}>
                      Section {s.name}
                    </option>
                  ))}
                </AppSelect>
              </div>
            </div>

            <div className="pt-2 flex justify-end">
              <button
                type="button"
                onClick={handlePreview}
                disabled={!targetSectionId || loadingPreview}
                className="px-4 py-2 text-xs font-semibold text-white bg-primary hover:bg-primary/90 disabled:opacity-50 rounded-lg shadow-xs transition inline-flex items-center gap-1.5 cursor-pointer"
              >
                {loadingPreview ? 'Analyzing Conflicts...' : 'Preview Copy & Conflicts'}
              </button>
            </div>
          </div>

          {/* Preview Results Table */}
          {previewData && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className="text-xs font-semibold text-foreground">
                    Preview Entries ({previewData.preview_items?.length || 0})
                  </span>
                  <span className="text-xs text-primary font-semibold">
                    ✓ {previewData.valid_count} ready
                  </span>
                  {previewData.conflict_count > 0 && (
                    <span className="text-xs text-destructive font-semibold">
                      ⚠ {previewData.conflict_count} with conflicts
                    </span>
                  )}
                </div>

                <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-foreground">
                  <input
                    type="checkbox"
                    checked={overwrite}
                    onChange={(e) => setOverwrite(e.target.checked)}
                    className="rounded text-primary focus:ring-ring"
                  />
                  Overwrite existing occupied slots
                </label>
              </div>

              <div className="border border-border rounded-lg overflow-hidden max-h-64 overflow-y-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-muted/50 text-muted-foreground font-semibold uppercase tracking-wider sticky top-0 border-b border-border">
                    <tr>
                      <th className="py-2.5 px-3 w-10 text-center">Select</th>
                      <th className="py-2.5 px-3">Slot</th>
                      <th className="py-2.5 px-3">Subject</th>
                      <th className="py-2.5 px-3">Target Teacher</th>
                      <th className="py-2.5 px-3">Status & Notes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {previewData.preview_items.map((item, idx) => (
                      <tr
                        key={idx}
                        className={!item.can_copy ? 'bg-destructive/10/40 text-muted-foreground' : 'hover:bg-muted/50'}
                      >
                        <td className="py-2.5 px-3 text-center">
                          <input
                            type="checkbox"
                            checked={Boolean(selectedItems[idx])}
                            disabled={!item.can_copy}
                            onChange={() => toggleSelect(idx)}
                            className="rounded text-primary focus:ring-ring disabled:opacity-30 cursor-pointer"
                          />
                        </td>
                        <td className="py-2.5 px-3 font-medium">
                          {item.day_name} - {item.source_period_name}
                        </td>
                        <td className="py-2.5 px-3 font-semibold text-foreground">
                          {item.subject_code} ({item.subject_name})
                        </td>
                        <td className="py-2.5 px-3">
                          {item.target_teacher_name || <span className="text-destructive italic">None assigned</span>}
                        </td>
                        <td className="py-2.5 px-3">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            {getStatusBadge(item.status, item.message)}
                            <span className="text-[11px] text-muted-foreground truncate max-w-xs">{item.message}</span>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3.5 border-t border-border flex items-center justify-between bg-muted/50 shrink-0">
          <div className="text-xs text-muted-foreground">
            {previewData ? (
              <span>
                Selected: <strong>{Object.values(selectedItems).filter(Boolean).length}</strong> slots
              </span>
            ) : null}
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm font-semibold text-muted-foreground hover:text-foreground bg-muted hover:bg-muted rounded-lg transition cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={handleConfirm}
              disabled={!previewData || Object.values(selectedItems).filter(Boolean).length === 0 || submitting}
              className="px-4 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 disabled:opacity-50 rounded-lg shadow-xs transition flex items-center gap-1.5 cursor-pointer"
            >
              {submitting ? 'Applying Copy...' : 'Confirm & Apply Copy'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
