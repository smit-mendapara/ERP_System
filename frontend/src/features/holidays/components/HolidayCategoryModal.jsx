import { useState, useEffect } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import holidaysApi from '../api/holidaysApi'
import Modal from '../../../components/ui/Modal'
import Button from '../../../components/ui/Button'
import Alert from '../../../components/ui/Alert'

export default function HolidayCategoryModal({
  isOpen,
  onClose,
  category = null,
}) {
  const queryClient = useQueryClient()
  const isEditing = Boolean(category?.id)

  const [formData, setFormData] = useState({
    name: '',
    code: '',
    description: '',
    is_active: true,
  })
  const [errorMsg, setErrorMsg] = useState('')

  useEffect(() => {
    if (category) {
      setFormData({
        name: category.name || '',
        code: category.code || '',
        description: category.description || '',
        is_active: category.is_active ?? true,
      })
    } else {
      setFormData({
        name: '',
        code: '',
        description: '',
        is_active: true,
      })
    }
    setErrorMsg('')
  }, [category, isOpen])

  const mutation = useMutation({
    mutationFn: (data) => {
      if (isEditing) {
        return holidaysApi.updateCategory(category.id, data)
      }
      return holidaysApi.createCategory(data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['holiday-categories'])
      queryClient.invalidateQueries(['holidays'])
      onClose()
    },
    onError: (err) => {
      const data = err.response?.data
      if (typeof data === 'object') {
        setErrorMsg(Object.values(data).flat().join(' '))
      } else {
        setErrorMsg(err.message || 'Failed to save holiday category.')
      }
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!formData.name.trim()) {
      setErrorMsg('Category name is required.')
      return
    }

    // Auto-generate code if empty
    let code = formData.code.trim().toUpperCase()
    if (!code) {
      code = formData.name.trim().toUpperCase().replace(/[^A-Z0-9]+/g, '_')
    }

    mutation.mutate({
      ...formData,
      name: formData.name.trim(),
      code,
    })
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEditing ? 'Edit Holiday Category' : 'Create Holiday Category'}
      maxWidth="max-w-md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {errorMsg && (
          <Alert variant="danger" onClose={() => setErrorMsg('')}>
            {errorMsg}
          </Alert>
        )}

        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
            Category Name *
          </label>
          <input
            type="text"
            required
            value={formData.name}
            onChange={(e) => {
              const name = e.target.value
              setFormData((prev) => ({
                ...prev,
                name,
                code: isEditing ? prev.code : name.toUpperCase().replace(/[^A-Z0-9]+/g, '_'),
              }))
            }}
            placeholder="e.g. National Holiday, Religious Festival"
            className="w-full text-sm rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
            Category Code *
          </label>
          <input
            type="text"
            required
            value={formData.code}
            onChange={(e) => setFormData((prev) => ({ ...prev, code: e.target.value.toUpperCase() }))}
            placeholder="e.g. NATIONAL, RELIGIOUS"
            className="w-full text-sm uppercase rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500 font-mono"
          />
          <p className="text-[11px] text-slate-500 mt-1">Unique uppercase code for system reference.</p>
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
            Description
          </label>
          <textarea
            rows={2}
            value={formData.description}
            onChange={(e) => setFormData((prev) => ({ ...prev, description: e.target.value }))}
            placeholder="Optional details or remarks about this holiday category..."
            className="w-full text-sm rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="pt-2">
          <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={formData.is_active}
              onChange={(e) => setFormData((prev) => ({ ...prev, is_active: e.target.checked }))}
              className="w-4 h-4 rounded text-indigo-600 focus:ring-indigo-500"
            />
            <span>Active category (available when adding holidays)</span>
          </label>
        </div>

        <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-200">
          <Button variant="secondary" type="button" onClick={onClose} disabled={mutation.isPending}>
            Cancel
          </Button>
          <Button variant="primary" type="submit" disabled={mutation.isPending}>
            {mutation.isPending ? 'Saving...' : isEditing ? 'Update Category' : 'Create Category'}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

