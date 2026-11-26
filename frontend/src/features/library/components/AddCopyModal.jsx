import React, { useState } from 'react'

import AppSelect from '@/components/ui/AppSelect'
export default function AddCopyModal({
  isOpen,
  onClose,
  onSubmit,
  books = [],
  preselectedBook = null,
}) {
  const [formData, setFormData] = useState({
    book_id: preselectedBook?.id || '',
    accession_number: '',
    barcode: '',
    purchase_price: '',
    shelf_location: '',
    condition: 'GOOD',
    notes: '',
  })
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (!isOpen) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!formData.book_id) {
      setError('Please select a book title.')
      return
    }
    setIsSubmitting(true)
    setError('')
    try {
      await onSubmit({
        ...formData,
        purchase_price: formData.purchase_price ? parseFloat(formData.purchase_price) : null,
      })
      onClose()
    } catch (err) {
      setError(err.response?.data?.detail || JSON.stringify(err.response?.data) || 'Failed to add copy.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-xl max-w-md w-full p-6 shadow-xl border border-border space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-bold text-foreground">Add Individual Physical Copy</h3>
          <button onClick={onClose} className="text-muted-foreground hover:text-muted-foreground text-lg">&times;</button>
        </div>

        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Book Title *</label>
            <AppSelect
              value={formData.book_id}
              onChange={(e) => setFormData({ ...formData, book_id: e.target.value })}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-medium"
              required
            >
              <option value="">Select Book Title...</option>
              {books.map((b) => (
                <option key={b.id} value={b.id}>{b.title}</option>
              ))}
            </AppSelect>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Accession No (Auto if blank)</label>
              <input
                type="text"
                placeholder="e.g. LIB-0001"
                value={formData.accession_number}
                onChange={(e) => setFormData({ ...formData, accession_number: e.target.value })}
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
              />
            </div>
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Barcode (Auto if blank)</label>
              <input
                type="text"
                placeholder="e.g. BC20260001"
                value={formData.barcode}
                onChange={(e) => setFormData({ ...formData, barcode: e.target.value })}
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Shelf / Rack Location</label>
              <input
                type="text"
                placeholder="e.g. Shelf B-4"
                value={formData.shelf_location}
                onChange={(e) => setFormData({ ...formData, shelf_location: e.target.value })}
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              />
            </div>
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Physical Condition</label>
              <AppSelect
                value={formData.condition}
                onChange={(e) => setFormData({ ...formData, condition: e.target.value })}
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              >
                <option value="NEW">New</option>
                <option value="EXCELLENT">Excellent</option>
                <option value="GOOD">Good</option>
                <option value="FAIR">Fair</option>
                <option value="POOR">Poor</option>
              </AppSelect>
            </div>
          </div>

          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Purchase / Replacement Price (₹)</label>
            <input
              type="number"
              step="0.01"
              placeholder="e.g. 450.00"
              value={formData.purchase_price}
              onChange={(e) => setFormData({ ...formData, purchase_price: e.target.value })}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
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
              className="px-5 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-bold shadow-xs disabled:opacity-50"
            >
              {isSubmitting ? 'Creating...' : 'Add Physical Copy'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
