import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import staffApi from '../api/staffApi'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import Modal from '@/components/ui/AppModal'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'

export default function StaffCategoryTab() {
  const queryClient = useQueryClient()
  const [modalOpen, setModalOpen] = useState(false)
  const [editingCategory, setEditingCategory] = useState(null)
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  // Form State
  const [formData, setFormData] = useState({
    name: '',
    code: '',
    is_teaching: false,
    description: '',
    is_active: true,
  })

  const { data: categories = [], isLoading } = useQuery({
    queryKey: ['staff-categories'],
    queryFn: () => staffApi.getCategories(),
  })

  const saveMutation = useMutation({
    mutationFn: (data) => {
      if (editingCategory) {
        return staffApi.updateCategory(editingCategory.id, data)
      }
      return staffApi.createCategory(data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['staff-categories'])
      setSuccessMessage(editingCategory ? 'Category updated successfully!' : 'Category created successfully!')
      setModalOpen(false)
      setTimeout(() => setSuccessMessage(''), 3000)
    },
    onError: (err) => {
      const detail = err.response?.data
      if (detail && typeof detail === 'object') {
        const firstKey = Object.keys(detail)[0]
        setErrorMessage(`${firstKey}: ${detail[firstKey]}`)
      } else {
        setErrorMessage(err.message || 'Failed to save staff category.')
      }
    },
  })

  const toggleActiveMutation = useMutation({
    mutationFn: ({ id, is_active }) => staffApi.updateCategory(id, { is_active }),
    onSuccess: () => {
      queryClient.invalidateQueries(['staff-categories'])
    },
  })

  const handleOpenCreate = () => {
    setEditingCategory(null)
    setFormData({
      name: '',
      code: '',
      is_teaching: false,
      description: '',
      is_active: true,
    })
    setErrorMessage('')
    setModalOpen(true)
  }

  const handleOpenEdit = (cat) => {
    setEditingCategory(cat)
    setFormData({
      name: cat.name,
      code: cat.code,
      is_teaching: cat.is_teaching,
      description: cat.description || '',
      is_active: cat.is_active,
    })
    setErrorMessage('')
    setModalOpen(true)
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    setErrorMessage('')
    saveMutation.mutate(formData)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-lg font-bold text-foreground">Staff Categories</h2>
          <p className="text-sm text-muted-foreground">
            Define roles and configure whether category members are classified as Teaching or Non-Teaching staff.
          </p>
        </div>
        <Button onClick={handleOpenCreate} size="sm">
          + Add Category
        </Button>
      </div>

      {successMessage && <Alert variant="success">{successMessage}</Alert>}

      <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-foreground">
            <thead className="bg-muted/50 border-b border-border text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              <tr>
                <th className="px-5 py-3">Category Name</th>
                <th className="px-5 py-3">Code</th>
                <th className="px-5 py-3">Classification</th>
                <th className="px-5 py-3">Staff Count</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-muted-foreground">
                    Loading categories...
                  </td>
                </tr>
              ) : categories.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-muted-foreground">
                    No staff categories found.
                  </td>
                </tr>
              ) : (
                categories.map((cat) => (
                  <tr key={cat.id} className="hover:bg-muted/50 transition-colors">
                    <td className="px-5 py-3.5 font-medium text-foreground">
                      <div>{cat.name}</div>
                      {cat.description && (
                        <div className="text-xs text-muted-foreground font-normal truncate max-w-xs">{cat.description}</div>
                      )}
                    </td>
                    <td className="px-5 py-3.5 font-mono text-xs text-muted-foreground">{cat.code}</td>
                    <td className="px-5 py-3.5">
                      {cat.is_teaching ? (
                        <Badge variant="primary">Teaching Staff</Badge>
                      ) : (
                        <Badge variant="neutral">Non-Teaching Staff</Badge>
                      )}
                    </td>
                    <td className="px-5 py-3.5 font-medium">{cat.staff_count ?? 0} members</td>
                    <td className="px-5 py-3.5">
                      {cat.is_active ? (
                        <Badge variant="success">Active</Badge>
                      ) : (
                        <Badge variant="danger">Inactive</Badge>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-right space-x-2">
                      <button
                        onClick={() => handleOpenEdit(cat)}
                        className="text-primary hover:text-primary text-xs font-semibold cursor-pointer"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() =>
                          toggleActiveMutation.mutate({ id: cat.id, is_active: !cat.is_active })
                        }
                        className={`text-xs font-semibold cursor-pointer ${
                          cat.is_active ? 'text-amber-600 hover:text-amber-800' : 'text-primary hover:text-primary'
                        }`}
                      >
                        {cat.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create / Edit Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingCategory ? 'Edit Staff Category' : 'Create Staff Category'}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {errorMessage && <Alert variant="danger">{errorMessage}</Alert>}

          <Input
            label="Category Name"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="e.g. Teacher, Principal, Accountant"
            required
          />

          <Input
            label="Identifier Code"
            value={formData.code}
            onChange={(e) => setFormData({ ...formData, code: e.target.value.toUpperCase() })}
            placeholder="e.g. TEACHER, ACC"
            required
          />

          <div className="bg-muted/50 p-3.5 rounded-lg border border-border">
            <label className="flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={formData.is_teaching}
                onChange={(e) => setFormData({ ...formData, is_teaching: e.target.checked })}
                className="w-4 h-4 text-primary rounded border-border focus:ring-ring cursor-pointer"
              />
              <div>
                <span className="text-sm font-semibold text-foreground">Teaching Staff Category</span>
                <p className="text-xs text-muted-foreground">
                  Enable if staff in this category can be assigned as Class Teachers or Subject Teachers.
                </p>
              </div>
            </label>
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Description (Optional)</label>
            <textarea
              rows={3}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 focus:border-primary focus:ring-1 focus:ring-ring"
              placeholder="Responsibilities and notes for this category..."
            />
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-border">
            <Button type="button" variant="secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={saveMutation.isPending}>
              {saveMutation.isPending ? 'Saving...' : editingCategory ? 'Save Changes' : 'Create Category'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

