import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import feesApi from '../api/feesApi'
import academicsApi from '../../academics/api/academicsApi'
import { formatPaise, rupeesInputToPaise } from '../utils/money'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
export default function FeeStructuresTab({ canEdit }) {
  const queryClient = useQueryClient()
  const [editingStructure, setEditingStructure] = useState(null)
  const [yearId, setYearId] = useState('')
  const [classId, setClassId] = useState('')
  const [notes, setNotes] = useState('')
  const [feeHeadId, setFeeHeadId] = useState('')
  const [amountRupees, setAmountRupees] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [draftItems, setDraftItems] = useState([])
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')

  const { data: years = [] } = useQuery({ queryKey: ['academicYears'], queryFn: academicsApi.getAcademicYears })
  const { data: classes = [] } = useQuery({
    queryKey: ['academicClasses', yearId],
    queryFn: () => academicsApi.getAcademicClasses(yearId),
    enabled: Boolean(yearId),
  })
  const { data: heads = [] } = useQuery({ queryKey: ['fee-heads'], queryFn: feesApi.getFeeHeads })
  const { data: structures = [], isLoading } = useQuery({
    queryKey: ['fee-structures'],
    queryFn: () => feesApi.getFeeStructures(),
  })

  const resetForm = () => {
    setEditingStructure(null)
    setYearId('')
    setClassId('')
    setNotes('')
    setDraftItems([])
    setFeeHeadId('')
    setAmountRupees('')
    setDueDate('')
    setError('')
  }

  const createMutation = useMutation({
    mutationFn: (payload) => feesApi.createFeeStructure(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fee-structures'] })
      queryClient.invalidateQueries({ queryKey: ['ledger-class-summary'] })
      resetForm()
      setFeedback('Fee structure created and activated.')
    },
    onError: (err) => setError(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed')),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => feesApi.updateFeeStructure(id, payload),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['fee-structures'] })
      queryClient.invalidateQueries({ queryKey: ['ledger-class-summary'] })
      resetForm()
      setFeedback(`Published new version v${res.version} (previous version preserved).`)
    },
    onError: (err) => setError(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed')),
  })

  const deleteMutation = useMutation({
    mutationFn: (id) => feesApi.deleteFeeStructure(id),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['fee-structures'] })
      queryClient.invalidateQueries({ queryKey: ['ledger-class-summary'] })
      setFeedback(res?.detail || 'Fee structure deleted.')
    },
    onError: (err) => setError(err.response?.data?.detail || 'Failed to delete fee structure.'),
  })

  const activateMutation = useMutation({
    mutationFn: (id) => feesApi.activateFeeStructure(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fee-structures'] })
      queryClient.invalidateQueries({ queryKey: ['ledger-class-summary'] })
    },
  })

  const handleStartEdit = (s) => {
    setEditingStructure(s)
    setYearId(s.academic_year)
    setClassId(s.class_obj)
    setNotes(s.notes || '')
    setDraftItems(
      (s.items || []).map((it, idx) => ({
        fee_head: it.fee_head,
        fee_head_name: it.fee_head_name,
        amount_paise: it.amount_paise,
        instalments_count: it.instalments_count,
        instalment_schedule: it.instalment_schedule,
        order: it.order ?? idx,
      }))
    )
    setError('')
    setFeedback('')
  }

  const addDraftItem = () => {
    const paise = rupeesInputToPaise(amountRupees)
    if (!feeHeadId || isNaN(paise) || paise <= 0 || !dueDate) {
      setError('Select fee head, valid amount in ₹, and due date.')
      return
    }
    const headObj = heads.find((h) => h.id === feeHeadId)
    setDraftItems((prev) => [
      ...prev.filter((p) => p.fee_head !== feeHeadId),
      {
        fee_head: feeHeadId,
        fee_head_name: headObj?.name || '',
        amount_paise: paise,
        instalments_count: 1,
        instalment_schedule: [{ sequence: 1, due_date: dueDate, amount_paise: paise }],
        order: prev.length,
      },
    ])
    setFeeHeadId('')
    setAmountRupees('')
    setError('')
  }

  const removeDraftItem = (idx) => {
    setDraftItems((prev) => prev.filter((_, i) => i !== idx))
  }

  const handleSaveStructure = (e) => {
    e.preventDefault()
    if (!yearId || !classId || draftItems.length === 0) {
      setError('Select academic year, class, and at least one fee head item.')
      return
    }
    const cleanedItems = draftItems.map(({ fee_head, amount_paise, instalments_count, instalment_schedule, order }) => ({
      fee_head,
      amount_paise,
      instalments_count,
      instalment_schedule,
      order,
    }))

    if (editingStructure) {
      updateMutation.mutate({
        id: editingStructure.id,
        payload: { notes, items: cleanedItems },
      })
    } else {
      createMutation.mutate({
        academic_year: yearId,
        class_obj: classId,
        notes,
        items: cleanedItems,
      })
    }
  }

  return (
    <div className="space-y-6">
      {feedback && (
        <div className="p-3 bg-primary/10 border border-primary/30 rounded-xl text-xs font-semibold text-primary">
          {feedback}
        </div>
      )}

      {canEdit && (
        <form onSubmit={handleSaveStructure} className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-foreground text-sm">
              {editingStructure
                ? `Edit Fee Structure (${editingStructure.class_name} — publishes new version)`
                : 'Create / Publish New Versioned Fee Structure'}
            </h3>
            {editingStructure && (
              <button type="button" onClick={resetForm} className="text-xs font-semibold text-muted-foreground hover:text-foreground cursor-pointer">
                Cancel Edit
              </button>
            )}
          </div>
          {error && <p className="text-xs text-rose-600">{error}</p>}

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <AppSelect
              value={yearId}
              disabled={Boolean(editingStructure)}
              onChange={(e) => {
                setYearId(e.target.value)
                setClassId('')
              }}
              className="px-3 py-2 text-xs border border-border rounded-lg bg-background disabled:bg-muted"
            >
              <option value="">Select Academic Year</option>
              {years.map((y) => (
                <option key={y.id} value={y.id}>{y.name}</option>
              ))}
            </AppSelect>
            <AppSelect
              value={classId}
              onChange={(e) => setClassId(e.target.value)}
              disabled={!yearId || Boolean(editingStructure)}
              className="px-3 py-2 text-xs border border-border rounded-lg bg-background disabled:bg-muted"
            >
              <option value="">Select Class</option>
              {classes.map((c) => (
                <option key={c.id} value={c.id}>{c.class_grade_name || c.name}</option>
              ))}
            </AppSelect>
            <input
              type="text"
              placeholder="Version Notes (optional)"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="px-3 py-2 text-xs border border-border rounded-lg"
            />
          </div>

          <div className="p-3 bg-muted/50 rounded-xl border border-border space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-2">
              <AppSelect
                value={feeHeadId}
                onChange={(e) => setFeeHeadId(e.target.value)}
                className="px-3 py-2 text-xs border border-border rounded-lg bg-background"
              >
                <option value="">Select Fee Head</option>
                {heads.filter((h) => h.is_active).map((h) => (
                  <option key={h.id} value={h.id}>{h.name}</option>
                ))}
              </AppSelect>
              <input
                type="text"
                placeholder="Annual Amount (₹)"
                value={amountRupees}
                onChange={(e) => setAmountRupees(e.target.value)}
                className="px-3 py-2 text-xs border border-border rounded-lg"
              />
              <input
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="px-3 py-2 text-xs border border-border rounded-lg"
              />
              <Button type="button" variant="secondary" onClick={addDraftItem}>
                + Add Line
              </Button>
            </div>

            {draftItems.length > 0 && (
              <div className="space-y-1">
                {draftItems.map((it, idx) => (
                  <div key={idx} className="flex items-center justify-between text-xs bg-background px-3 py-2 rounded border border-border">
                    <span className="font-semibold">{it.fee_head_name}</span>
                    <div className="flex items-center gap-3">
                      <span>{formatPaise(it.amount_paise)} (Due {it.instalment_schedule?.[0]?.due_date})</span>
                      <button
                        type="button"
                        onClick={() => removeDraftItem(idx)}
                        className="text-rose-600 hover:text-rose-800 font-semibold cursor-pointer"
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <Button type="submit" disabled={createMutation.isPending || updateMutation.isPending}>
            {createMutation.isPending || updateMutation.isPending
              ? 'Saving Version...'
              : editingStructure
              ? 'Publish New Version'
              : 'Save & Activate Fee Structure'}
          </Button>
        </form>
      )}

      <div className="bg-background rounded-2xl border border-border shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-xs text-muted-foreground">Loading fee structures...</div>
        ) : (
          <table className="w-full text-left text-xs text-foreground">
            <thead className="bg-muted/50 border-b border-border uppercase text-[11px] font-bold text-muted-foreground">
              <tr>
                <th className="py-3 px-4">Academic Year</th>
                <th className="py-3 px-4">Class</th>
                <th className="py-3 px-4">Version</th>
                <th className="py-3 px-4">Annual Total</th>
                <th className="py-3 px-4">Status</th>
                {canEdit && <th className="py-3 px-4 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {structures.map((s) => (
                <tr key={s.id}>
                  <td className="py-3 px-4">{s.academic_year_name}</td>
                  <td className="py-3 px-4 font-semibold text-foreground">{s.class_name}</td>
                  <td className="py-3 px-4 font-mono">v{s.version}</td>
                  <td className="py-3 px-4 font-semibold">{formatPaise(s.total_annual_paise)}</td>
                  <td className="py-3 px-4">
                    <Badge variant={s.is_active ? 'success' : 'neutral'}>
                      {s.is_active ? 'Active' : 'Archived'}
                    </Badge>
                  </td>
                  {canEdit && (
                    <td className="py-3 px-4 text-right">
                      <div className="flex items-center justify-end gap-3">
                        <button
                          type="button"
                          onClick={() => handleStartEdit(s)}
                          className="text-xs font-semibold text-primary hover:text-primary cursor-pointer"
                        >
                          Edit
                        </button>
                        {!s.is_active && (
                          <button
                            type="button"
                            onClick={() => activateMutation.mutate(s.id)}
                            className="text-xs font-semibold text-primary hover:text-primary cursor-pointer"
                          >
                            Activate
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => {
                            if (window.confirm(`Delete or deactivate fee structure ${s.class_name} v${s.version}?`)) {
                              deleteMutation.mutate(s.id)
                            }
                          }}
                          disabled={deleteMutation.isPending}
                          className="text-xs font-semibold text-rose-600 hover:text-rose-800 cursor-pointer"
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
