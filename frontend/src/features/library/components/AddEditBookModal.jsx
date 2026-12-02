import React, { useState, useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { libraryApi } from '../api/libraryApi'
import AppSelect from '@/components/ui/AppSelect'

export default function AddEditBookModal({
  isOpen,
  onClose,
  onSubmit,
  initialBook = null,
  categories = [],
  authors = [],
  publishers = [],
}) {
  const queryClient = useQueryClient()
  const [formData, setFormData] = useState({
    title: '',
    subtitle: '',
    isbn: '',
    edition: '',
    publication_year: '',
    language: 'English',
    subject: '',
    category_id: '',
    publisher_id: '',
    author_ids: [],
    description: '',
  })
  const [coverFile, setCoverFile] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')

  // Custom Author addition state
  const [localAuthors, setLocalAuthors] = useState(authors)
  const [isAddingAuthor, setIsAddingAuthor] = useState(false)
  const [newAuthorName, setNewAuthorName] = useState('')
  const [isCreatingAuthor, setIsCreatingAuthor] = useState(false)
  const [authorError, setAuthorError] = useState('')

  useEffect(() => {
    setLocalAuthors(authors)
  }, [authors])

  const handleCreateAuthor = async (e) => {
    e?.preventDefault()
    const trimmed = newAuthorName.trim()
    if (!trimmed) {
      setAuthorError('Author name is required.')
      return
    }

    // Check if already in list (case-insensitive)
    const existing = localAuthors.find(
      (a) => a.name.toLowerCase() === trimmed.toLowerCase()
    )
    if (existing) {
      if (!formData.author_ids.includes(existing.id)) {
        setFormData((prev) => ({
          ...prev,
          author_ids: [...prev.author_ids, existing.id],
        }))
      }
      setIsAddingAuthor(false)
      setNewAuthorName('')
      setAuthorError('')
      return
    }

    setIsCreatingAuthor(true)
    setAuthorError('')
    try {
      const created = await libraryApi.createAuthor({ name: trimmed })
      setLocalAuthors((prev) => [...prev, created])
      setFormData((prev) => ({
        ...prev,
        author_ids: [...prev.author_ids, created.id],
      }))
      queryClient.invalidateQueries({ queryKey: ['library-authors'] })
      setNewAuthorName('')
      setIsAddingAuthor(false)
    } catch (err) {
      const msg =
        err.response?.data?.name?.[0] ||
        err.response?.data?.detail ||
        'Failed to add custom author.'
      setAuthorError(msg)
    } finally {
      setIsCreatingAuthor(false)
    }
  }

  useEffect(() => {
    if (initialBook) {
      setFormData({
        title: initialBook.title || '',
        subtitle: initialBook.subtitle || '',
        isbn: initialBook.isbn || '',
        edition: initialBook.edition || '',
        publication_year: initialBook.publication_year || '',
        language: initialBook.language || 'English',
        subject: initialBook.subject || '',
        category_id: initialBook.category?.id || '',
        publisher_id: initialBook.publisher?.id || '',
        author_ids: initialBook.authors?.map((a) => a.id) || [],
        description: initialBook.description || '',
      })
    } else {
      setFormData({
        title: '',
        subtitle: '',
        isbn: '',
        edition: '',
        publication_year: '',
        language: 'English',
        subject: '',
        category_id: '',
        publisher_id: '',
        author_ids: [],
        description: '',
      })
    }
    setCoverFile(null)
    setError('')
  }, [initialBook, isOpen])

  if (!isOpen) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!formData.title.trim()) {
      setError('Title is required.')
      return
    }
    setIsSubmitting(true)
    setError('')
    try {
      const payload = {
        ...formData,
        publication_year: formData.publication_year ? parseInt(formData.publication_year) : null,
        cover_image: coverFile,
      }
      await onSubmit(payload)
      onClose()
    } catch (err) {
      setError(err.response?.data?.detail || JSON.stringify(err.response?.data) || 'Failed to save book.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleAuthorToggle = (authorId) => {
    setFormData((prev) => {
      const exists = prev.author_ids.includes(authorId)
      return {
        ...prev,
        author_ids: exists
          ? prev.author_ids.filter((id) => id !== authorId)
          : [...prev.author_ids, authorId],
      }
    })
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-xl max-w-2xl w-full p-6 shadow-xl border border-border max-h-[90vh] overflow-y-auto space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-bold text-foreground">
            {initialBook ? 'Edit Book Catalogue Entry' : 'Add New Book Title to Catalogue'}
          </h3>
          <button onClick={onClose} className="text-muted-foreground hover:text-muted-foreground text-lg">&times;</button>
        </div>

        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Book Title *</label>
            <input
              type="text"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder="e.g. Fundamental Concepts of Physics"
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-medium focus:outline-hidden focus:ring-2 focus:ring-ring"
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Subtitle</label>
              <input
                type="text"
                value={formData.subtitle}
                onChange={(e) => setFormData({ ...formData, subtitle: e.target.value })}
                placeholder="Optional subtitle..."
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              />
            </div>
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">ISBN</label>
              <input
                type="text"
                value={formData.isbn}
                onChange={(e) => setFormData({ ...formData, isbn: e.target.value })}
                placeholder="e.g. 978-0-123456-47-2"
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Edition</label>
              <input
                type="text"
                value={formData.edition}
                onChange={(e) => setFormData({ ...formData, edition: e.target.value })}
                placeholder="e.g. 3rd Edition"
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              />
            </div>
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Pub Year</label>
              <input
                type="number"
                value={formData.publication_year}
                onChange={(e) => setFormData({ ...formData, publication_year: e.target.value })}
                placeholder="e.g. 2024"
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono"
              />
            </div>
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Language</label>
              <input
                type="text"
                value={formData.language}
                onChange={(e) => setFormData({ ...formData, language: e.target.value })}
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Category / Genre</label>
              <AppSelect
                value={formData.category_id}
                onChange={(e) => setFormData({ ...formData, category_id: e.target.value })}
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              >
                <option value="">Select Category...</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </AppSelect>
            </div>
            <div>
              <label className="block text-2xs font-bold text-foreground uppercase mb-1">Publisher</label>
              <AppSelect
                value={formData.publisher_id}
                onChange={(e) => setFormData({ ...formData, publisher_id: e.target.value })}
                className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              >
                <option value="">Select Publisher...</option>
                {publishers.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </AppSelect>
            </div>
          </div>

          {/* Authors Selection & Custom Author Creation */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="block text-2xs font-bold text-foreground uppercase">Authors</label>
              <button
                type="button"
                onClick={() => {
                  setIsAddingAuthor((prev) => !prev)
                  setAuthorError('')
                }}
                className="text-xs text-primary hover:underline font-semibold cursor-pointer flex items-center gap-1"
              >
                <span>{isAddingAuthor ? 'Cancel' : '+ Add Custom Author'}</span>
              </button>
            </div>

            {isAddingAuthor && (
              <div className="p-2.5 bg-muted/70 border border-primary/20 rounded-xl space-y-1.5">
                <p className="text-2xs font-semibold text-foreground uppercase tracking-wider">
                  New Custom Author
                </p>
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="Enter author name..."
                    value={newAuthorName}
                    onChange={(e) => setNewAuthorName(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault()
                        handleCreateAuthor()
                      }
                    }}
                    className="flex-1 px-3 py-1.5 bg-background border border-border rounded-lg text-xs focus:ring-2 focus:ring-ring focus:outline-hidden"
                    autoFocus
                  />
                  <button
                    type="button"
                    onClick={handleCreateAuthor}
                    disabled={isCreatingAuthor}
                    className="px-3 py-1.5 bg-primary text-white text-xs font-semibold rounded-lg hover:bg-primary/90 disabled:opacity-50 cursor-pointer shrink-0 transition"
                  >
                    {isCreatingAuthor ? 'Adding...' : 'Add'}
                  </button>
                </div>
                {authorError && (
                  <p className="text-xs text-destructive font-medium">{authorError}</p>
                )}
              </div>
            )}

            <div className="max-h-28 overflow-y-auto p-2 bg-muted/50 border border-border rounded-xl grid grid-cols-2 gap-2 text-xs">
              {localAuthors.length === 0 ? (
                <div className="col-span-2 text-center text-muted-foreground py-2 text-xs">
                  No authors yet. Click "+ Add Custom Author" above!
                </div>
              ) : (
                localAuthors.map((a) => (
                  <label key={a.id} className="flex items-center space-x-2 cursor-pointer select-none">
                    <input
                      type="checkbox"
                      checked={formData.author_ids.includes(a.id)}
                      onChange={() => handleAuthorToggle(a.id)}
                      className="rounded-sm text-primary h-3.5 w-3.5"
                    />
                    <span className="truncate">{a.name}</span>
                  </label>
                ))
              )}
            </div>
          </div>

          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Cover Image (Optional)</label>
            <input
              type="file"
              accept="image/*"
              onChange={(e) => setCoverFile(e.target.files[0] || null)}
              className="w-full text-xs text-muted-foreground file:mr-4 file:py-1.5 file:px-3 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-primary/10 file:text-primary hover:file:bg-primary/15"
            />
          </div>

          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">Description / Synopsis</label>
            <textarea
              rows={3}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs"
              placeholder="Book summary or notes..."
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
              {isSubmitting ? 'Saving...' : initialBook ? 'Update Catalogue' : 'Save Book'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
