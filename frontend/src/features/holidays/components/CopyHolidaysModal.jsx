import { useState, useEffect } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import holidaysApi from '../api/holidaysApi'
import Modal from '@/components/ui/AppModal'
import Button from '@/components/ui/AppButton'
import Alert from '@/components/ui/AppAlert'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
export default function CopyHolidaysModal({
  isOpen,
  onClose,
  academicYears = [],
  currentAcademicYearId = '',
}) {
  const queryClient = useQueryClient()

  const [sourceYearId, setSourceYearId] = useState('')
  const [destYearId, setDestYearId] = useState('')
  const [previewData, setPreviewData] = useState(null)
  const [selectedIds, setSelectedIds] = useState(new Set())
  const [errorMsg, setErrorMsg] = useState('')
  const [successMsg, setSuccessMsg] = useState('')

  // Initialize source and destination years
  useEffect(() => {
    if (isOpen) {
      setErrorMsg('')
      setSuccessMsg('')
      setPreviewData(null)
      setSelectedIds(new Set())

      if (academicYears.length >= 2) {
        // Default dest to current active year, source to another year
        const active = academicYears.find((y) => y.id === currentAcademicYearId) || academicYears.find((y) => y.is_active) || academicYears[0]
        const remaining = academicYears.filter((y) => y.id !== active?.id)
        setDestYearId(active?.id || '')
        setSourceYearId(remaining[0]?.id || '')
      } else if (academicYears.length === 1) {
        setSourceYearId(academicYears[0].id)
        setDestYearId(academicYears[0].id)
      }
    }
  }, [isOpen, academicYears, currentAcademicYearId])

  // Preview mutation
  const previewMutation = useMutation({
    mutationFn: () =>
      holidaysApi.copyPreview({
        source_academic_year: sourceYearId,
        destination_academic_year: destYearId,
      }),
    onSuccess: (data) => {
      setPreviewData(data)
      setErrorMsg('')
      // Pre-select holidays that can be copied cleanly without conflicts
      const cleanIds = new Set(
        data.holidays
          .filter((h) => h.can_copy && (!h.conflicts || h.conflicts.length === 0))
          .map((h) => h.source_id)
      )
      setSelectedIds(cleanIds)
    },
    onError: (err) => {
      setPreviewData(null)
      const data = err.response?.data
      if (typeof data === 'object') {
        setErrorMsg(Object.values(data).flat().join(' '))
      } else {
        setErrorMsg(err.message || 'Failed to fetch holiday preview.')
      }
    },
  })

  // Auto-fetch preview whenever source or dest changes
  useEffect(() => {
    if (isOpen && sourceYearId && destYearId && sourceYearId !== destYearId) {
      previewMutation.mutate()
    } else {
      setPreviewData(null)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sourceYearId, destYearId, isOpen])

  // Confirm Copy mutation
  const copyMutation = useMutation({
    mutationFn: () =>
      holidaysApi.copyConfirm({
        source_academic_year: sourceYearId,
        destination_academic_year: destYearId,
        holiday_ids: Array.from(selectedIds),
      }),
    onSuccess: (data) => {
      setSuccessMsg(`Successfully copied ${data.copied_count} holiday(s) to destination academic year.`)
      queryClient.invalidateQueries(['holidays'])
      queryClient.invalidateQueries(['holiday-calendar'])
      setTimeout(() => {
        onClose()
      }, 1500)
    },
    onError: (err) => {
      const data = err.response?.data
      if (typeof data === 'object') {
        setErrorMsg(Object.values(data).flat().join(' '))
      } else {
        setErrorMsg(err.message || 'Failed to copy holidays.')
      }
    },
  })

  const handleSelectAll = (e) => {
    if (e.target.checked && previewData?.holidays) {
      const eligible = previewData.holidays.filter((h) => h.can_copy).map((h) => h.source_id)
      setSelectedIds(new Set(eligible))
    } else {
      setSelectedIds(new Set())
    }
  }

  const handleToggleSelect = (id) => {
    setSelectedIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) {
        next.delete(id)
      } else {
        next.add(id)
      }
      return next
    })
  }

  const eligibleCount = previewData?.holidays?.filter((h) => h.can_copy).length || 0
  const isAllSelected = eligibleCount > 0 && selectedIds.size === eligibleCount

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Copy Holidays from Previous Academic Year"
      maxWidth="max-w-4xl"
    >
      <div className="space-y-5">
        {errorMsg && (
          <Alert variant="danger" onClose={() => setErrorMsg('')}>
            {errorMsg}
          </Alert>
        )}
        {successMsg && (
          <Alert variant="success" onClose={() => setSuccessMsg('')}>
            {successMsg}
          </Alert>
        )}

        <p className="text-sm text-muted-foreground">
          Replicate holiday schedules into a target academic year. Dates will be calculated and shifted
          by the academic year difference. Existing source-year records will never be modified.
        </p>

        {/* Academic Year Selectors */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 bg-muted/50 p-4 rounded-xl border border-border">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Source Academic Year
            </label>
            <AppSelect
              value={sourceYearId}
              onChange={(e) => setSourceYearId(e.target.value)}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">Select source year...</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id} disabled={y.id === destYearId}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Destination Academic Year
            </label>
            <AppSelect
              value={destYearId}
              onChange={(e) => setDestYearId(e.target.value)}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">Select destination year...</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id} disabled={y.id === sourceYearId}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>
        </div>

        {sourceYearId === destYearId && sourceYearId !== '' && (
          <div className="p-3 text-sm rounded-lg bg-amber-50 text-amber-800 border border-amber-200">
            Source and destination academic years must be different.
          </div>
        )}

        {/* Preview Table */}
        {previewMutation.isPending && (
          <div className="py-12 text-center text-muted-foreground">
            <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2"></div>
            <p className="text-sm">Calculating date shifts and checking destination conflicts...</p>
          </div>
        )}

        {previewData && (
          <div className="space-y-3">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>
                Found <strong>{previewData.holidays.length}</strong> holiday(s) in source year.
                Date shift: <strong>{previewData.year_diff > 0 ? `+${previewData.year_diff}` : previewData.year_diff} year(s)</strong>.
              </span>
              <span>
                Selected: <strong>{selectedIds.size}</strong> of {eligibleCount} eligible
              </span>
            </div>

            {previewData.holidays.length === 0 ? (
              <div className="p-8 text-center text-muted-foreground bg-muted/50 rounded-xl border border-dashed border-border">
                No active holidays found in the selected source academic year.
              </div>
            ) : (
              <div className="border border-border rounded-xl overflow-hidden max-h-96 overflow-y-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider sticky top-0 border-b border-border">
                    <tr>
                      <th className="p-3 w-10 text-center">
                        <input
                          type="checkbox"
                          checked={isAllSelected}
                          onChange={handleSelectAll}
                          disabled={eligibleCount === 0}
                          className="w-4 h-4 rounded text-primary focus:ring-ring"
                        />
                      </th>
                      <th className="p-3">Holiday</th>
                      <th className="p-3">Category</th>
                      <th className="p-3">Source Dates</th>
                      <th className="p-3">Calculated Target</th>
                      <th className="p-3">Status / Conflicts</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {previewData.holidays.map((h) => {
                      const isSelected = selectedIds.has(h.source_id)
                      const hasConflicts = h.conflicts && h.conflicts.length > 0
                      const isOutside = h.outside_destination_year

                      return (
                        <tr
                          key={h.source_id}
                          className={`hover:bg-muted/50 transition ${
                            !h.can_copy ? 'opacity-60 bg-muted/50' : ''
                          }`}
                        >
                          <td className="p-3 text-center">
                            <input
                              type="checkbox"
                              checked={isSelected}
                              onChange={() => handleToggleSelect(h.source_id)}
                              disabled={!h.can_copy}
                              className="w-4 h-4 rounded text-primary focus:ring-ring"
                            />
                          </td>
                          <td className="p-3">
                            <div className="font-semibold text-foreground">{h.name}</div>
                            {h.description && (
                              <div className="text-xs text-muted-foreground line-clamp-1">{h.description}</div>
                            )}
                          </td>
                          <td className="p-3">
                            <Badge variant="default">{h.category_name}</Badge>
                          </td>
                          <td className="p-3 text-xs text-muted-foreground whitespace-nowrap">
                            {h.source_start_date === h.source_end_date ? (
                              h.source_start_date
                            ) : (
                              <span>
                                {h.source_start_date} <br />
                                to {h.source_end_date}
                              </span>
                            )}
                          </td>
                          <td className="p-3 text-xs font-medium text-primary whitespace-nowrap">
                            {h.calculated_start_date === h.calculated_end_date ? (
                              <span>{h.calculated_start_date}</span>
                            ) : (
                              <span>
                                {h.calculated_start_date} <br />
                                to {h.calculated_end_date}
                              </span>
                            )}
                            <div className="text-[11px] text-muted-foreground">
                              {h.duration_days} day{h.duration_days > 1 ? 's' : ''}
                            </div>
                          </td>
                          <td className="p-3 text-xs">
                            {hasConflicts ? (
                              <div className="space-y-1">
                                <Badge variant="danger">Conflict Detected</Badge>
                                <div className="text-[11px] text-rose-600">
                                  {h.conflicts.map((c) => c.name).join(', ')}
                                </div>
                              </div>
                            ) : isOutside ? (
                              <Badge variant="warning">Outside Target Year</Badge>
                            ) : (
                              <Badge variant="success">Ready to Copy</Badge>
                            )}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* Action Buttons */}
        <div className="flex items-center justify-between pt-4 border-t border-border">
          <Button variant="secondary" onClick={onClose} disabled={copyMutation.isPending}>
            Cancel
          </Button>

          <Button
            variant="primary"
            onClick={() => copyMutation.mutate()}
            disabled={
              copyMutation.isPending ||
              selectedIds.size === 0 ||
              !previewData ||
              sourceYearId === destYearId
            }
          >
            {copyMutation.isPending
              ? 'Copying Holidays...'
              : `Confirm & Copy (${selectedIds.size}) Holidays`}
          </Button>
        </div>
      </div>
    </Modal>
  )
}

