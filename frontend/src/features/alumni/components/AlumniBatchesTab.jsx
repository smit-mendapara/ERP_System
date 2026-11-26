import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { alumniApi } from '../api/alumniApi'
import { api } from '../../../services/api'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
export default function AlumniBatchesTab({ batches = [], isPrincipal = false, onBatchesChanged }) {
  const [modalOpen, setModalOpen] = useState(false)
  const [editingBatch, setEditingBatch] = useState(null)
  const [formData, setFormData] = useState({
    name: '',
    graduating_academic_year: '',
    graduating_class: '',
    is_active: true,
  })
  const [isSaving, setIsSaving] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [deleteError, setDeleteError] = useState('')

  // Academic years
  const { data: years = [] } = useQuery({
    queryKey: ['academic-years'],
    queryFn: async () => {
      const res = await api.get('/academics/academic-years/')
      return res.data.results || res.data
    },
  })

  // Academic classes
  const { data: classes = [] } = useQuery({
    queryKey: ['academic-classes', formData.graduating_academic_year],
    queryFn: async () => {
      const params = formData.graduating_academic_year ? { academic_year: formData.graduating_academic_year } : {}
      const res = await api.get('/academics/academic-classes/', { params })
      return res.data.results || res.data
    },
  })

  const openCreateModal = () => {
    setEditingBatch(null)
    setFormData({
      name: '',
      graduating_academic_year: years[0]?.id || '',
      graduating_class: '',
      is_active: true,
    })
    setErrorMsg('')
    setModalOpen(true)
  }

  const openEditModal = (batch) => {
    setEditingBatch(batch)
    setFormData({
      name: batch.name,
      graduating_academic_year: batch.graduating_academic_year,
      graduating_class: batch.graduating_class || '',
      is_active: batch.is_active,
    })
    setErrorMsg('')
    setModalOpen(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorMsg('')
    try {
      setIsSaving(true)
      const payload = {
        name: formData.name.trim(),
        graduating_academic_year: formData.graduating_academic_year,
        graduating_class: formData.graduating_class || null,
        is_active: formData.is_active,
      }
      if (editingBatch) {
        await alumniApi.updateBatch(editingBatch.id, payload)
      } else {
        await alumniApi.createBatch(payload)
      }
      setModalOpen(false)
      if (onBatchesChanged) onBatchesChanged()
    } catch (err) {
      setErrorMsg(err.response?.data?.name?.[0] || err.response?.data?.detail || err.message || 'Failed to save batch.')
    } finally {
      setIsSaving(false)
    }
  }

  const handleDelete = async (batch) => {
    setDeleteError('')
    if (!window.confirm(`Are you sure you want to delete passing-out batch '${batch.name}'?`)) {
      return
    }
    try {
      await alumniApi.deleteBatch(batch.id)
      if (onBatchesChanged) onBatchesChanged()
    } catch (err) {
      setDeleteError(err.response?.data?.detail || err.response?.data?.[0] || err.message || 'Cannot delete batch.')
    }
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold text-foreground">Passing-Out Batches</h3>
          <p className="text-xs text-muted-foreground">
            Define graduation cohorts (e.g., &quot;Class of 2026&quot;) to organize alumni records.
          </p>
        </div>

        {!isPrincipal && (
          <button
            type="button"
            onClick={openCreateModal}
            className="inline-flex items-center px-4 py-2 bg-primary text-white font-semibold text-xs rounded-xl hover:bg-primary/90 shadow-xs transition"
          >
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            Create Batch Cohort
          </button>
        )}
      </div>

      {deleteError && (
        <div className="p-3 bg-destructive/10 border border-destructive/30 text-destructive text-xs rounded-xl flex items-center justify-between">
          <span>{deleteError}</span>
          <button type="button" onClick={() => setDeleteError('')} className="text-destructive hover:text-destructive font-bold ml-2">×</button>
        </div>
      )}

      {/* Batches Table */}
      <div className="bg-background rounded-xl border border-border overflow-hidden shadow-xs">
        {batches.length === 0 ? (
          <div className="p-12 text-center text-muted-foreground text-sm">
            No passing-out batches configured yet.
          </div>
        ) : (
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-muted/50 text-foreground">
              <tr>
                <th className="px-4 py-3 text-left font-semibold">Cohort Name</th>
                <th className="px-4 py-3 text-left font-semibold">Graduating Year</th>
                <th className="px-4 py-3 text-left font-semibold">Graduating Class</th>
                <th className="px-4 py-3 text-left font-semibold">Registered Alumni</th>
                <th className="px-4 py-3 text-left font-semibold">Status</th>
                <th className="px-4 py-3 text-left font-semibold">Created By</th>
                {!isPrincipal && <th className="px-4 py-3 text-right font-semibold">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-background">
              {batches.map((b) => (
                <tr key={b.id} className="hover:bg-muted/50 transition">
                  <td className="px-4 py-3 font-semibold text-foreground">{b.name}</td>
                  <td className="px-4 py-3 text-muted-foreground">{b.graduating_academic_year_name || 'N/A'}</td>
                  <td className="px-4 py-3 text-muted-foreground">{b.graduating_class_name || 'N/A'}</td>
                  <td className="px-4 py-3">
                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-bold bg-primary/10 text-primary">
                      {b.alumni_count} alumni
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={b.is_active ? 'success' : 'neutral'}>
                      {b.is_active ? 'Active' : 'Inactive'}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">{b.created_by_name}</td>
                  {!isPrincipal && (
                    <td className="px-4 py-3 text-right space-x-1.5 whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => openEditModal(b)}
                        className="px-2.5 py-1 text-xs font-semibold text-primary hover:text-primary bg-primary/10 hover:bg-primary/15 rounded-lg transition"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(b)}
                        className="px-2.5 py-1 text-xs font-semibold text-rose-600 hover:text-rose-800 bg-rose-50 hover:bg-rose-100 rounded-lg transition"
                      >
                        Delete
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
          <div className="bg-background rounded-2xl shadow-2xl max-w-md w-full overflow-hidden border border-border">
            <div className="px-6 py-4 border-b border-border flex items-center justify-between bg-muted/50">
              <h3 className="text-base font-bold text-foreground">
                {editingBatch ? 'Edit Passing-Out Batch' : 'Create Passing-Out Batch'}
              </h3>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="text-muted-foreground hover:text-muted-foreground p-1.5 rounded-lg hover:bg-muted/50 transition"
              >
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <form onSubmit={handleSubmit} className="p-6 space-y-4 text-xs">
              {errorMsg && (
                <div className="p-3 bg-destructive/10 border border-destructive/30 text-destructive rounded-xl">
                  {errorMsg}
                </div>
              )}

              <div>
                <label className="block font-semibold text-foreground mb-1">Batch Cohort Name *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Class of 2026"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  className="w-full rounded-xl border-border text-xs focus:border-primary focus:ring-ring"
                />
              </div>

              <div>
                <label className="block font-semibold text-foreground mb-1">Graduating Academic Year *</label>
                <AppSelect
                  required
                  value={formData.graduating_academic_year}
                  onChange={(e) => setFormData({ ...formData, graduating_academic_year: e.target.value })}
                  className="w-full rounded-xl border-border text-xs focus:border-primary focus:ring-ring"
                >
                  <option value="">Select Academic Year...</option>
                  {years.map((y) => (
                    <option key={y.id} value={y.id}>{y.name}</option>
                  ))}
                </AppSelect>
              </div>

              <div>
                <label className="block font-semibold text-foreground mb-1">Graduating Academic Class (Optional)</label>
                <AppSelect
                  value={formData.graduating_class}
                  onChange={(e) => setFormData({ ...formData, graduating_class: e.target.value })}
                  className="w-full rounded-xl border-border text-xs focus:border-primary focus:ring-ring"
                >
                  <option value="">None / All Classes</option>
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.class_grade_name || c.name || `Class ${c.id.slice(0, 8)}`}
                    </option>
                  ))}
                </AppSelect>
              </div>

              <div className="pt-1">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                    className="rounded border-border text-primary focus:ring-ring"
                  />
                  <span className="font-semibold text-foreground">Batch is Active</span>
                </label>
                <p className="text-[11px] text-muted-foreground mt-0.5 ml-6">
                  Inactive batches cannot receive new student promotions.
                </p>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 border border-border text-foreground font-medium rounded-xl hover:bg-muted/50 transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSaving}
                  className="px-5 py-2 bg-primary text-white font-semibold rounded-xl hover:bg-primary/90 shadow-xs transition disabled:opacity-50"
                >
                  {isSaving ? 'Saving...' : editingBatch ? 'Save Changes' : 'Create Batch'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
