import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import holidaysApi from '../api/holidaysApi'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import Alert from '@/components/ui/AppAlert'
import HolidayCategoryModal from './HolidayCategoryModal'

export default function HolidayCategoriesTab({
  categories = [],
  isLoading = false,
  isSchoolAdmin = true,
}) {
  const queryClient = useQueryClient()
  const [modalOpen, setModalOpen] = useState(false)
  const [editingCategory, setEditingCategory] = useState(null)
  const [feedback, setFeedback] = useState({ type: '', message: '' })

  const toggleMutation = useMutation({
    mutationFn: (id) => holidaysApi.toggleCategoryActive(id),
    onSuccess: (updated) => {
      queryClient.invalidateQueries(['holiday-categories'])
      queryClient.invalidateQueries(['holidays'])
      setFeedback({
        type: 'success',
        message: `Category "${updated.name}" is now ${updated.is_active ? 'Active' : 'Inactive'}.`,
      })
      setTimeout(() => setFeedback({ type: '', message: '' }), 4000)
    },
    onError: (err) => {
      const data = err.response?.data
      const msg = typeof data === 'object' ? Object.values(data).flat().join(' ') : err.message
      setFeedback({
        type: 'danger',
        message: msg || 'Failed to update category status.',
      })
    },
  })

  const handleEdit = (cat) => {
    setEditingCategory(cat)
    setModalOpen(true)
  }

  const handleCreate = () => {
    setEditingCategory(null)
    setModalOpen(true)
  }

  return (
    <div className="space-y-6">
      {feedback.message && (
        <Alert variant={feedback.type} onClose={() => setFeedback({ type: '', message: '' })}>
          {feedback.message}
        </Alert>
      )}

      {/* Header and Add Action */}
      <div className="bg-background p-5 rounded-xl border border-border shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-semibold text-foreground">Holiday Categories</h3>
          <p className="text-sm text-muted-foreground">
            Configure classification types for single-day and multi-day school holidays.
          </p>
        </div>

        {isSchoolAdmin && (
          <Button variant="primary" onClick={handleCreate} className="shrink-0">
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            Add Category
          </Button>
        )}
      </div>

      {/* Categories Table */}
      <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-12 text-center text-muted-foreground">Loading categories...</div>
        ) : categories.length === 0 ? (
          <div className="py-12 text-center text-muted-foreground">
            No holiday categories found. Add your first category to get started.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider border-b border-border">
                <tr>
                  <th className="p-4">Category Name</th>
                  <th className="p-4">Code</th>
                  <th className="p-4">Description</th>
                  <th className="p-4 text-center">Status</th>
                  {isSchoolAdmin && <th className="p-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {categories.map((cat) => (
                  <tr key={cat.id} className="hover:bg-muted/50 transition">
                    <td className="p-4 font-semibold text-foreground">
                      <div className="flex items-center gap-2">
                        <span
                          className={`w-2.5 h-2.5 rounded-full ${
                            cat.is_active ? 'bg-primary' : 'bg-slate-300'
                          }`}
                        />
                        {cat.name}
                      </div>
                    </td>
                    <td className="p-4 font-mono text-xs text-muted-foreground font-semibold">
                      {cat.code}
                    </td>
                    <td className="p-4 text-xs text-muted-foreground max-w-xs">
                      {cat.description || <span className="italic text-muted-foreground">None</span>}
                    </td>
                    <td className="p-4 text-center">
                      <Badge variant={cat.is_active ? 'success' : 'default'}>
                        {cat.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </td>
                    {isSchoolAdmin && (
                      <td className="p-4 text-right">
                        <div className="inline-flex items-center gap-2">
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => handleEdit(cat)}
                            className="text-xs"
                          >
                            Edit
                          </Button>
                          <Button
                            variant="secondary"
                            size="sm"
                            disabled={toggleMutation.isPending}
                            onClick={() => toggleMutation.mutate(cat.id)}
                            className={`text-xs ${
                              cat.is_active
                                ? 'text-amber-700 hover:bg-amber-50'
                                : 'text-primary hover:bg-primary/10'
                            }`}
                          >
                            {cat.is_active ? 'Deactivate' : 'Activate'}
                          </Button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modalOpen && (
        <HolidayCategoryModal
          isOpen={modalOpen}
          onClose={() => {
            setModalOpen(false)
            setEditingCategory(null)
          }}
          category={editingCategory}
        />
      )}
    </div>
  )
}

