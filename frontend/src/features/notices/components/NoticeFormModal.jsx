import React, { useState, useEffect } from 'react'
import { noticesApi } from '../api/noticesApi'
import showToast from '@/utils/toast'
import MarkdownRenderer from './MarkdownRenderer'

const ALL_ROLES = [
  { id: 'ALL', label: 'All School Community' },
  { id: 'STUDENT', label: 'Students' },
  { id: 'PARENT', label: 'Parents' },
  { id: 'TEACHER', label: 'Teachers' },
  { id: 'STAFF', label: 'Staff (Non-Teaching)' },
  { id: 'ALUMNI', label: 'Alumni' },
]

const TEACHER_ALLOWED_ROLES = [
  { id: 'STUDENT', label: 'Students' },
  { id: 'PARENT', label: 'Parents' },
  { id: 'TEACHER', label: 'Teachers' },
]

export default function NoticeFormModal({ isOpen, onClose, notice = null, isTeacher = false, onSuccess }) {
  const [title, setTitle] = useState('')
  const [bodyMarkdown, setBodyMarkdown] = useState('')
  const [targetRoles, setTargetRoles] = useState(['STUDENT'])
  const [targetClasses, setTargetClasses] = useState([])
  const [publishAt, setPublishAt] = useState('')
  const [expireAt, setExpireAt] = useState('')
  const [hasNoExpiry, setHasNoExpiry] = useState(true)

  const [availableClasses, setAvailableClasses] = useState([])
  const [existingAttachments, setExistingAttachments] = useState([])
  const [newFiles, setNewFiles] = useState([])
  const [activeTab, setActiveTab] = useState('write') // 'write' or 'preview'
  const [isSubmitting, setIsSubmitting] = useState(false)

  const roleOptions = isTeacher ? TEACHER_ALLOWED_ROLES : ALL_ROLES

  // Load available classes & initialize form
  useEffect(() => {
    if (isOpen) {
      noticesApi.getAssignedClasses().then(setAvailableClasses).catch(console.error)

      if (notice) {
        setTitle(notice.title || '')
        setBodyMarkdown(notice.body_markdown || '')
        setTargetRoles(notice.target_roles || ['STUDENT'])
        setTargetClasses(notice.target_classes || [])
        setExistingAttachments(notice.attachments || [])
        setNewFiles([])

        if (notice.publish_at) {
          const dt = new Date(notice.publish_at)
          setPublishAt(new Date(dt.getTime() - dt.getTimezoneOffset() * 60000).toISOString().slice(0, 16))
        } else {
          setPublishAt(new Date().toISOString().slice(0, 16))
        }

        if (notice.expire_at) {
          const edt = new Date(notice.expire_at)
          setExpireAt(new Date(edt.getTime() - edt.getTimezoneOffset() * 60000).toISOString().slice(0, 16))
          setHasNoExpiry(false)
        } else {
          setExpireAt('')
          setHasNoExpiry(true)
        }
      } else {
        // Reset for new notice
        setTitle('')
        setBodyMarkdown('')
        setTargetRoles(isTeacher ? ['STUDENT'] : ['ALL'])
        setTargetClasses([])
        setExistingAttachments([])
        setNewFiles([])
        setHasNoExpiry(true)
        setExpireAt('')

        const now = new Date()
        setPublishAt(new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16))
      }
    }
  }, [isOpen, notice, isTeacher])

  if (!isOpen) return null

  // Classes are disabled if target_roles contains ALL, STAFF, or ALUMNI
  const isClassTargetingDisabled =
    targetRoles.includes('ALL') ||
    targetRoles.includes('STAFF') ||
    targetRoles.includes('ALUMNI') ||
    (!targetRoles.some((r) => ['STUDENT', 'PARENT', 'TEACHER'].includes(r)))

  const handleRoleToggle = (roleId) => {
    if (roleId === 'ALL') {
      setTargetRoles(['ALL'])
      setTargetClasses([])
      return
    }

    let updated = targetRoles.filter((r) => r !== 'ALL')
    if (updated.includes(roleId)) {
      updated = updated.filter((r) => r !== roleId)
    } else {
      updated.push(roleId)
    }

    if (updated.length === 0) {
      updated = [roleId]
    }

    // If new set has STAFF or ALUMNI, clear classes
    if (updated.includes('STAFF') || updated.includes('ALUMNI')) {
      setTargetClasses([])
    }

    setTargetRoles(updated)
  }

  const handleClassToggle = (classId) => {
    if (targetClasses.includes(classId)) {
      setTargetClasses(targetClasses.filter((id) => id !== classId))
    } else {
      setTargetClasses([...targetClasses, classId])
    }
  }

  const handleFileChange = (e) => {
    const selected = Array.from(e.target.files)
    const totalCount = existingAttachments.length + newFiles.length + selected.length
    if (totalCount > 5) {
      showToast.error('A notice cannot have more than 5 attachments in total.')
      return
    }

    for (const f of selected) {
      if (f.size > 5 * 1024 * 1024) {
        showToast.error(`File '${f.name}' exceeds the maximum allowed size of 5 MB.`)
        return
      }
    }

    setNewFiles([...newFiles, ...selected])
  }

  const handleRemoveExistingAttachment = async (attachmentId) => {
    if (!notice) return
    try {
      await noticesApi.removeAttachment(notice.id, attachmentId)
      setExistingAttachments(existingAttachments.filter((a) => a.id !== attachmentId))
      showToast.success('Attachment removed.')
    } catch (err) {
      showToast.error(err?.response?.data?.detail || 'Failed to remove attachment.')
    }
  }

  const handleSubmit = async (saveAsDraft = false) => {
    if (!title.trim()) {
      showToast.error('Notice title is required.')
      return
    }
    if (!bodyMarkdown.trim()) {
      showToast.error('Notice body content is required.')
      return
    }
    if (targetRoles.length === 0) {
      showToast.error('At least one target role must be selected.')
      return
    }
    if (isTeacher && targetClasses.length === 0) {
      showToast.error('Teachers must target at least one assigned class.')
      return
    }
    if (!publishAt) {
      showToast.error('Publication date and time is required.')
      return
    }
    if (!hasNoExpiry && expireAt && new Date(publishAt) > new Date(expireAt)) {
      showToast.error('Expiry date must be on or after publication date.')
      return
    }

    try {
      setIsSubmitting(true)

      const payload = {
        title: title.trim(),
        body_markdown: bodyMarkdown,
        target_roles: targetRoles,
        target_classes: isClassTargetingDisabled ? [] : targetClasses,
        publish_at: new Date(publishAt).toISOString(),
        expire_at: hasNoExpiry || !expireAt ? null : new Date(expireAt).toISOString(),
        save_as_draft: saveAsDraft,
      }

      let savedNotice
      if (notice) {
        savedNotice = await noticesApi.updateNotice(notice.id, payload)
      } else {
        savedNotice = await noticesApi.createNotice(payload)
      }

      // Upload new attachments if any
      if (newFiles.length > 0) {
        for (let i = 0; i < newFiles.length; i++) {
          await noticesApi.uploadAttachment(savedNotice.id, newFiles[i], i)
        }
      }

      showToast.success(notice ? 'Notice updated successfully.' : saveAsDraft ? 'Notice saved as draft.' : 'Notice published successfully.')
      onSuccess()
      onClose()
    } catch (err) {
      const respData = err?.response?.data
      if (typeof respData === 'object' && respData !== null) {
        const msg = Object.entries(respData)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`)
          .join(' | ')
        showToast.error(msg || 'Failed to save notice.')
      } else {
        showToast.error(err?.message || 'Failed to save notice.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  const isScheduled = publishAt && new Date(publishAt) > new Date()

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-2xl max-w-3xl w-full p-6 shadow-xl border border-border space-y-5 max-h-[92vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-border pb-4">
          <div>
            <h2 className="text-xl font-bold text-foreground">
              {notice ? 'Edit Notice' : 'Create Notice'}
            </h2>
            <p className="text-xs text-muted-foreground mt-0.5">
              Broadcast announcements with audience targeting, markdown body, and attachments.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-muted-foreground hover:text-muted-foreground hover:bg-muted transition"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Scrollable Form Body */}
        <div className="flex-1 overflow-y-auto pr-2 space-y-4">
          {/* Title */}
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Notice Title <span className="text-destructive">*</span>
            </label>
            <input
              type="text"
              maxLength={200}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Annual Sports Meet 2026 Schedule"
              className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
            />
          </div>

          {/* Body Markdown with Live Preview Tabs */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold text-foreground">
                Body Content (Markdown) <span className="text-destructive">*</span>
              </label>
              <div className="flex items-center space-x-1 bg-muted p-0.5 rounded-lg text-xs font-medium">
                <button
                  type="button"
                  onClick={() => setActiveTab('write')}
                  className={`px-2.5 py-1 rounded-md transition ${
                    activeTab === 'write' ? 'bg-background text-primary shadow-2xs font-semibold' : 'text-muted-foreground'
                  }`}
                >
                  Edit
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab('preview')}
                  className={`px-2.5 py-1 rounded-md transition ${
                    activeTab === 'preview' ? 'bg-background text-primary shadow-2xs font-semibold' : 'text-muted-foreground'
                  }`}
                >
                  Preview
                </button>
              </div>
            </div>

            {activeTab === 'write' ? (
              <textarea
                rows={7}
                value={bodyMarkdown}
                onChange={(e) => setBodyMarkdown(e.target.value)}
                placeholder="Write announcement in markdown (supports # headings, **bold**, *italic*, lists, tables, > quotes)..."
                className="w-full px-3 py-2 text-sm border border-border rounded-xl font-mono text-foreground focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition resize-y"
              />
            ) : (
              <div className="min-h-[160px] p-3 border border-border rounded-xl bg-muted/50 max-h-64 overflow-y-auto">
                {bodyMarkdown.trim() ? (
                  <MarkdownRenderer content={bodyMarkdown} />
                ) : (
                  <span className="text-xs text-muted-foreground italic">No content to preview yet.</span>
                )}
              </div>
            )}
          </div>

          {/* Target Audience Roles */}
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1.5">
              Target Audience Roles <span className="text-destructive">*</span>
            </label>
            <div className="flex flex-wrap gap-2">
              {roleOptions.map((r) => {
                const isSelected = targetRoles.includes(r.id)
                return (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => handleRoleToggle(r.id)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition ${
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
            {isTeacher && (
              <p className="text-[11px] text-muted-foreground mt-1">
                Teachers may only publish to Students, Parents, or Teachers in their assigned classes.
              </p>
            )}
          </div>

          {/* Target Classes (M2M) */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold text-foreground">
                Target Specific Classes (Optional)
              </label>
              {isClassTargetingDisabled && (
                <span className="text-[11px] text-amber-600 font-medium">
                  Classes disabled because audience includes All, Staff, or Alumni.
                </span>
              )}
            </div>

            <div
              className={`grid grid-cols-2 sm:grid-cols-3 gap-2 max-h-36 overflow-y-auto p-2 rounded-xl border ${
                isClassTargetingDisabled ? 'bg-muted/50 border-border opacity-60 pointer-events-none' : 'border-border bg-background'
              }`}
            >
              {availableClasses.map((cls) => {
                const isSelected = targetClasses.includes(cls.id)
                return (
                  <button
                    key={cls.id}
                    type="button"
                    disabled={isClassTargetingDisabled}
                    onClick={() => handleClassToggle(cls.id)}
                    className={`px-2.5 py-1.5 rounded-lg text-xs font-medium text-left truncate border transition ${
                      isSelected
                        ? 'bg-primary/10 border-primary/30 text-primary font-semibold'
                        : 'bg-background border-border text-foreground hover:bg-muted/50'
                    }`}
                  >
                    {cls.class_name || cls.name}
                  </button>
                )
              })}
              {availableClasses.length === 0 && (
                <span className="text-xs text-muted-foreground col-span-3 py-2 text-center">
                  No classes available.
                </span>
              )}
            </div>
          </div>

          {/* Publication Window (publish_at, expire_at) */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                Publish Date & Time <span className="text-destructive">*</span>
              </label>
              <input
                type="datetime-local"
                value={publishAt}
                onChange={(e) => setPublishAt(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
              />
              <span className="text-[11px] text-muted-foreground">
                {isScheduled ? 'Will be scheduled for future publication' : 'Will publish immediately'}
              </span>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-xs font-semibold text-foreground">Expiry Date & Time</label>
                <label className="flex items-center space-x-1.5 cursor-pointer text-xs text-muted-foreground">
                  <input
                    type="checkbox"
                    checked={hasNoExpiry}
                    onChange={(e) => {
                      setHasNoExpiry(e.target.checked)
                      if (e.target.checked) setExpireAt('')
                    }}
                    className="rounded text-primary focus:ring-ring"
                  />
                  <span>Never expires</span>
                </label>
              </div>
              <input
                type="datetime-local"
                disabled={hasNoExpiry}
                value={expireAt}
                onChange={(e) => setExpireAt(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition disabled:bg-muted/50 disabled:text-muted-foreground"
              />
            </div>
          </div>

          {/* Attachments Section */}
          <div className="space-y-2 border-t border-border pt-3">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-foreground">
                Attachments (Images / PDFs, max 5 MB each, max 5 total)
              </label>
              <span className="text-[11px] text-muted-foreground">
                {existingAttachments.length + newFiles.length} / 5 files
              </span>
            </div>

            {/* List existing attachments */}
            {existingAttachments.length > 0 && (
              <div className="space-y-1.5">
                {existingAttachments.map((att) => (
                  <div
                    key={att.id}
                    className="flex items-center justify-between p-2 rounded-xl bg-muted/50 border border-border text-xs"
                  >
                    <div className="flex items-center space-x-2 truncate">
                      <span>{att.file_type === 'PDF' ? '📄' : '🖼️'}</span>
                      <span className="font-medium text-foreground truncate">{att.original_filename}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleRemoveExistingAttachment(att.id)}
                      className="text-destructive hover:text-destructive text-xs font-medium ml-2 shrink-0"
                    >
                      Remove
                    </button>
                  </div>
                ))}
              </div>
            )}

            {/* List new files */}
            {newFiles.length > 0 && (
              <div className="space-y-1.5">
                {newFiles.map((f, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between p-2 rounded-xl bg-primary/10/50 border border-primary/30 text-xs"
                  >
                    <div className="flex items-center space-x-2 truncate">
                      <span>📎</span>
                      <span className="font-medium text-foreground truncate">{f.name}</span>
                      <span className="text-[10px] text-muted-foreground">({(f.size / 1024).toFixed(0)} KB)</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setNewFiles(newFiles.filter((_, i) => i !== idx))}
                      className="text-destructive hover:text-destructive text-xs font-medium ml-2 shrink-0"
                    >
                      Remove
                    </button>
                  </div>
                ))}
              </div>
            )}

            {existingAttachments.length + newFiles.length < 5 && (
              <label className="flex items-center justify-center p-3 border-2 border-dashed border-border hover:border-indigo-400 rounded-xl cursor-pointer text-xs text-muted-foreground hover:text-primary transition">
                <input
                  type="file"
                  multiple
                  accept=".jpg,.jpeg,.png,.webp,.pdf"
                  onChange={handleFileChange}
                  className="hidden"
                />
                <svg className="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
                <span>Add Files (Images or PDF)</span>
              </label>
            )}
          </div>
        </div>

        {/* Action Buttons */}
        <div className="border-t border-border pt-3 flex items-center justify-between">
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className="px-4 py-2 text-xs font-semibold text-foreground bg-muted hover:bg-muted rounded-xl transition disabled:opacity-50"
          >
            Cancel
          </button>

          <div className="flex items-center space-x-2">
            <button
              type="button"
              disabled={isSubmitting}
              onClick={() => handleSubmit(true)}
              className="px-4 py-2 text-xs font-semibold text-foreground bg-muted hover:bg-muted border border-border rounded-xl transition disabled:opacity-50"
            >
              Save as Draft
            </button>
            <button
              type="button"
              disabled={isSubmitting}
              onClick={() => handleSubmit(false)}
              className="px-4 py-2 text-xs font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl shadow-xs transition disabled:opacity-50"
            >
              {isSubmitting
                ? 'Saving...'
                : isScheduled
                ? 'Schedule Notice'
                : 'Publish Notice'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
