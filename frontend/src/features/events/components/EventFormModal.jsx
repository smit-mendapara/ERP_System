import React, { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { eventsApi } from '../api/eventsApi'
import {
  EVENT_CATEGORIES,
  TEACHER_CATEGORIES,
  AUDIENCE_ROLES,
  TEACHER_ROLES,
} from '../constants'
import MarkdownRenderer from '../../notices/components/MarkdownRenderer'

import AppSelect from '@/components/ui/AppSelect'
export default function EventFormModal({ eventId, isTeacher = false, onClose, onSuccess }) {
  const queryClient = useQueryClient()
  const isEditing = !!eventId

  // Form state
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState(isTeacher ? 'ACADEMIC' : 'ACADEMIC')
  const [startAt, setStartAt] = useState('')
  const [endAt, setEndAt] = useState('')
  const [isAllDay, setIsAllDay] = useState(false)
  const [location, setLocation] = useState('')
  const [audienceRoles, setAudienceRoles] = useState(['STUDENT'])
  const [audienceClasses, setAudienceClasses] = useState([])
  const [descriptionMarkdown, setDescriptionMarkdown] = useState('')
  const [previewTab, setPreviewTab] = useState('write') // 'write' | 'preview'
  const [existingAttachments, setExistingAttachments] = useState([])
  const [pendingFiles, setPendingFiles] = useState([])
  const [validationError, setValidationError] = useState('')

  // Categories & roles options based on user role
  const categoryOptions = isTeacher ? TEACHER_CATEGORIES : EVENT_CATEGORIES
  const roleOptions = isTeacher ? TEACHER_ROLES : AUDIENCE_ROLES

  // Fetch academic classes
  const { data: classes = [] } = useQuery({
    queryKey: ['academic-classes'],
    queryFn: eventsApi.getAcademicClasses,
  })

  // Fetch event details if editing
  const { data: eventData, isLoading: isLoadingEvent } = useQuery({
    queryKey: ['event-edit', eventId],
    queryFn: () => eventsApi.getEvent(eventId),
    enabled: isEditing,
  })

  useEffect(() => {
    if (eventData) {
      setTitle(eventData.title || '')
      setCategory(eventData.category || 'ACADEMIC')
      if (eventData.start_at) {
        setStartAt(new Date(eventData.start_at).toISOString().slice(0, 16))
      }
      if (eventData.end_at) {
        setEndAt(new Date(eventData.end_at).toISOString().slice(0, 16))
      }
      setIsAllDay(!!eventData.is_all_day)
      setLocation(eventData.location || '')
      setAudienceRoles(eventData.audience_roles || ['STUDENT'])
      setAudienceClasses((eventData.audience_classes || []).map((c) => c.id))
      setDescriptionMarkdown(eventData.description_markdown || '')
      setExistingAttachments(eventData.attachments || [])
    }
  }, [eventData])

  // Class targeting availability
  const hasAll = audienceRoles.includes('ALL')
  const hasStaffOrAlumni = audienceRoles.includes('STAFF') || audienceRoles.includes('ALUMNI')
  const hasAllowedClassRole =
    audienceRoles.includes('STUDENT') ||
    audienceRoles.includes('PARENT') ||
    audienceRoles.includes('TEACHER')

  const canTargetClasses = !hasAll && !hasStaffOrAlumni && hasAllowedClassRole

  // Handle role toggle
  const toggleRole = (roleVal) => {
    setValidationError('')
    if (roleVal === 'ALL') {
      if (audienceRoles.includes('ALL')) {
        setAudienceRoles([])
      } else {
        setAudienceRoles(['ALL'])
        setAudienceClasses([])
      }
      return
    }

    let next = audienceRoles.filter((r) => r !== 'ALL')
    if (next.includes(roleVal)) {
      next = next.filter((r) => r !== roleVal)
    } else {
      next.push(roleVal)
    }

    if (next.includes('STAFF') || next.includes('ALUMNI')) {
      setAudienceClasses([])
    }
    setAudienceRoles(next)
  }

  // Handle class toggle
  const toggleClass = (classId) => {
    if (!canTargetClasses) return
    setValidationError('')
    setAudienceClasses((prev) =>
      prev.includes(classId) ? prev.filter((id) => id !== classId) : [...prev, classId]
    )
  }

  // Handle file addition
  const handleFileChange = (e) => {
    const files = Array.from(e.target.files || [])
    const totalCount = existingAttachments.length + pendingFiles.length + files.length
    if (totalCount > 5) {
      setValidationError('Maximum of 5 attachments allowed per event.')
      return
    }

    for (const f of files) {
      if (f.size > 5 * 1024 * 1024) {
        setValidationError(`File "${f.name}" exceeds the 5 MB limit.`)
        return
      }
      const ext = f.name.slice(f.name.lastIndexOf('.')).toLowerCase()
      if (!['.jpg', '.jpeg', '.png', '.webp', '.pdf'].includes(ext)) {
        setValidationError(`File "${f.name}" has an unsupported format. Allowed: JPG, PNG, WEBP, PDF.`)
        return
      }
    }

    setValidationError('')
    setPendingFiles((prev) => [...prev, ...files])
  }

  // Remove existing attachment
  const removeExistingAttachment = async (attId) => {
    try {
      await eventsApi.removeAttachment(eventId, attId)
      setExistingAttachments((prev) => prev.filter((a) => a.id !== attId))
    } catch {
      setValidationError('Failed to remove attachment.')
    }
  }

  // Remove pending file
  const removePendingFile = (idx) => {
    setPendingFiles((prev) => prev.filter((_, i) => i !== idx))
  }

  // Form submission mutation
  const mutation = useMutation({
    mutationFn: async (saveAsDraft) => {
      // Validate
      if (!title.trim()) throw new Error('Title is required.')
      if (!startAt) throw new Error('Start date/time is required.')
      if (!endAt) throw new Error('End date/time is required.')
      if (new Date(endAt) < new Date(startAt)) throw new Error('End date/time cannot be before start date/time.')
      if (audienceRoles.length === 0) throw new Error('At least one audience role must be selected.')

      const payload = {
        title: title.trim(),
        description_markdown: descriptionMarkdown || '',
        category,
        start_at: new Date(startAt).toISOString(),
        end_at: new Date(endAt).toISOString(),
        is_all_day: isAllDay,
        location: location.trim(),
        audience_roles: audienceRoles,
        audience_classes: canTargetClasses ? audienceClasses : [],
        save_as_draft: saveAsDraft,
      }

      let savedEvent
      if (isEditing) {
        savedEvent = await eventsApi.updateEvent(eventId, payload)
      } else {
        savedEvent = await eventsApi.createEvent(payload)
      }

      // Upload any pending attachments
      if (pendingFiles.length > 0) {
        for (const file of pendingFiles) {
          await eventsApi.uploadAttachment(savedEvent.id, file)
        }
      }

      return savedEvent
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['events-list'] })
      queryClient.invalidateQueries({ queryKey: ['calendar-items'] })
      queryClient.invalidateQueries({ queryKey: ['portal-events'] })
      if (onSuccess) onSuccess()
      onClose()
    },
    onError: (err) => {
      const msg = err.response?.data?.detail || err.response?.data?.message || err.message || 'Operation failed.'
      setValidationError(typeof msg === 'object' ? JSON.stringify(msg) : msg)
    },
  })

  if (isLoadingEvent) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs">
        <div className="bg-background rounded-2xl p-8 text-center text-muted-foreground">
          <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2" />
          <p className="text-xs">Loading event form...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs">
      <div className="bg-background rounded-2xl shadow-2xl border border-border max-w-3xl w-full max-h-[92vh] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Header */}
        <div className="p-5 border-b border-border flex items-center justify-between bg-muted/50">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              {isEditing ? 'Edit Event' : 'Create New Event'}
            </h2>
            <p className="text-xs text-muted-foreground">
              {isTeacher
                ? 'Publish class-specific event to your assigned classes.'
                : 'Schedule or publish schoolwide or targeted events.'}
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-muted-foreground hover:text-muted-foreground rounded-full h-8 w-8 flex items-center justify-center hover:bg-muted transition-colors"
          >
            ✕
          </button>
        </div>

        {/* Form Body */}
        <div className="p-6 overflow-y-auto space-y-5 flex-1">
          {validationError && (
            <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700 font-medium">
              ⚠️ {validationError}
            </div>
          )}

          {/* Title */}
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Event Title <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Annual Sports Meet 2026"
              className="w-full text-xs p-2.5 rounded-lg border border-border focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none"
            />
          </div>

          {/* Category & Location */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                Category <span className="text-rose-500">*</span>
              </label>
              <AppSelect
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full text-xs p-2.5 rounded-lg border border-border bg-background focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none"
              >
                {categoryOptions.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </AppSelect>
            </div>

            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                Location / Venue
              </label>
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="e.g. School Auditorium or Ground"
                className="w-full text-xs p-2.5 rounded-lg border border-border focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none"
              >
              </input>
            </div>
          </div>

          {/* Date, Time & All Day */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                Start Date & Time <span className="text-rose-500">*</span>
              </label>
              <input
                type="datetime-local"
                value={startAt}
                onChange={(e) => setStartAt(e.target.value)}
                className="w-full text-xs p-2.5 rounded-lg border border-border focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                End Date & Time <span className="text-rose-500">*</span>
              </label>
              <input
                type="datetime-local"
                value={endAt}
                onChange={(e) => setEndAt(e.target.value)}
                className="w-full text-xs p-2.5 rounded-lg border border-border focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none"
              />
            </div>

            <div className="flex items-center h-10">
              <label className="flex items-center gap-2 cursor-pointer select-none text-xs font-medium text-foreground">
                <input
                  type="checkbox"
                  checked={isAllDay}
                  onChange={(e) => setIsAllDay(e.target.checked)}
                  className="rounded text-primary focus:ring-ring h-4 w-4"
                />
                <span>All Day Event</span>
              </label>
            </div>
          </div>

          {/* Audience Roles */}
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1.5">
              Target Audience Roles <span className="text-rose-500">*</span>
            </label>
            <div className="flex items-center gap-2 flex-wrap">
              {roleOptions.map((r) => {
                const isSelected = audienceRoles.includes(r.value)
                return (
                  <button
                    key={r.value}
                    type="button"
                    onClick={() => toggleRole(r.value)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-all ${
                      isSelected
                        ? 'bg-primary text-white border-primary shadow-xs'
                        : 'bg-background text-muted-foreground border-border hover:border-border'
                    }`}
                  >
                    {r.label}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Audience Classes */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold text-foreground">
                Target Classes {isTeacher && <span className="text-rose-500">*</span>}
              </label>
              {!canTargetClasses && (
                <span className="text-[11px] text-muted-foreground italic">
                  Not applicable for current role selection (Schoolwide)
                </span>
              )}
            </div>

            <div
              className={`p-3 rounded-lg border border-border max-h-36 overflow-y-auto ${
                !canTargetClasses ? 'bg-muted/50 opacity-60 pointer-events-none' : 'bg-background'
              }`}
            >
              {classes.length === 0 ? (
                <p className="text-xs text-muted-foreground italic">No classes available.</p>
              ) : (
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {classes.map((c) => {
                    const isSelected = audienceClasses.includes(c.id)
                    return (
                      <button
                        key={c.id}
                        type="button"
                        onClick={() => toggleClass(c.id)}
                        className={`text-left px-2.5 py-1.5 rounded border text-xs truncate transition-all ${
                          isSelected
                            ? 'bg-primary/10 border-primary/30 text-primary font-semibold'
                            : 'bg-background border-border text-muted-foreground hover:border-border'
                        }`}
                      >
                        {c.name || c.class_grade_name}
                      </button>
                    )
                  })}
                </div>
              )}
            </div>
          </div>

          {/* Description (Markdown with live preview) */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold text-foreground">Description (Markdown)</label>
              <div className="inline-flex rounded-lg border border-border p-0.5 bg-muted text-xs">
                <button
                  type="button"
                  onClick={() => setPreviewTab('write')}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition-all ${
                    previewTab === 'write' ? 'bg-background text-primary shadow-xs' : 'text-muted-foreground'
                  }`}
                >
                  Write
                </button>
                <button
                  type="button"
                  onClick={() => setPreviewTab('preview')}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition-all ${
                    previewTab === 'preview' ? 'bg-background text-primary shadow-xs' : 'text-muted-foreground'
                  }`}
                >
                  Preview
                </button>
              </div>
            </div>

            {previewTab === 'write' ? (
              <textarea
                rows={5}
                value={descriptionMarkdown}
                onChange={(e) => setDescriptionMarkdown(e.target.value)}
                placeholder="Markdown formatted description, schedules, guidelines, contact details..."
                className="w-full text-xs font-mono p-3 rounded-lg border border-border focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none"
              />
            ) : (
              <div className="p-4 rounded-lg border border-border min-h-[120px] bg-muted/50 prose prose-sm max-w-none">
                {descriptionMarkdown ? (
                  <MarkdownRenderer content={descriptionMarkdown} />
                ) : (
                  <p className="text-xs text-muted-foreground italic">No description written yet.</p>
                )}
              </div>
            )}
          </div>

          {/* Attachments Section */}
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1.5">
              Attachments (Images & PDFs, max 5, up to 5 MB each)
            </label>

            {/* Existing Attachments */}
            {existingAttachments.length > 0 && (
              <div className="mb-2 space-y-1.5">
                {existingAttachments.map((att) => (
                  <div
                    key={att.id}
                    className="flex items-center justify-between p-2 rounded-lg bg-muted/50 border border-border text-xs"
                  >
                    <span className="truncate">{att.original_filename}</span>
                    <button
                      type="button"
                      onClick={() => removeExistingAttachment(att.id)}
                      className="text-rose-600 hover:text-rose-800 text-[11px] font-semibold ml-2"
                    >
                      Delete
                    </button>
                  </div>
                ))}
              </div>
            )}

            {/* Pending Files to upload */}
            {pendingFiles.length > 0 && (
              <div className="mb-2 space-y-1.5">
                {pendingFiles.map((file, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between p-2 rounded-lg bg-primary/10/50 border border-primary/30 text-xs text-primary"
                  >
                    <span className="truncate">{file.name}</span>
                    <button
                      type="button"
                      onClick={() => removePendingFile(idx)}
                      className="text-rose-600 hover:text-rose-800 text-[11px] font-semibold ml-2"
                    >
                      Remove
                    </button>
                  </div>
                ))}
              </div>
            )}

            {existingAttachments.length + pendingFiles.length < 5 && (
              <input
                type="file"
                multiple
                accept=".jpg,.jpeg,.png,.webp,.pdf"
                onChange={handleFileChange}
                className="block w-full text-xs text-muted-foreground file:mr-4 file:py-2 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-primary/10 file:text-primary hover:file:bg-primary/15 cursor-pointer"
              />
            )}
          </div>
        </div>

        {/* Footer Buttons */}
        <div className="p-4 border-t border-border bg-muted/50 flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={onClose}
            disabled={mutation.isPending}
            className="px-4 py-2 rounded-lg text-xs font-semibold text-foreground bg-background border border-border hover:bg-muted/50 transition-colors"
          >
            Cancel
          </button>

          <div className="flex items-center gap-2">
            {!isEditing && (
              <button
                type="button"
                onClick={() => mutation.mutate(true)}
                disabled={mutation.isPending}
                className="px-4 py-2 rounded-lg text-xs font-semibold text-foreground bg-muted hover:bg-muted border border-border transition-colors disabled:opacity-50"
              >
                Save as Draft
              </button>
            )}

            <button
              type="button"
              onClick={() => mutation.mutate(false)}
              disabled={mutation.isPending}
              className="px-5 py-2 rounded-lg text-xs font-semibold text-white bg-primary hover:bg-primary/90 shadow-xs transition-colors disabled:opacity-50"
            >
              {mutation.isPending
                ? 'Saving...'
                : isEditing
                ? 'Update Event'
                : 'Publish Event'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
