import React, { useState, useEffect } from 'react'
import { noticesApi } from '../api/noticesApi'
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
  const [error, setError] = useState(null)

  const roleOptions = isTeacher ? TEACHER_ALLOWED_ROLES : ALL_ROLES

  // Load available classes & initialize form
  useEffect(() => {
    if (isOpen) {
      setError(null)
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
      setError('A notice cannot have more than 5 attachments in total.')
      return
    }

    for (const f of selected) {
      if (f.size > 5 * 1024 * 1024) {
        setError(`File '${f.name}' exceeds the maximum allowed size of 5 MB.`)
        return
      }
    }

    setError(null)
    setNewFiles([...newFiles, ...selected])
  }

  const handleRemoveExistingAttachment = async (attachmentId) => {
    if (!notice) return
    try {
      await noticesApi.removeAttachment(notice.id, attachmentId)
      setExistingAttachments(existingAttachments.filter((a) => a.id !== attachmentId))
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to remove attachment.')
    }
  }

  const handleSubmit = async (saveAsDraft = false) => {
    if (!title.trim()) {
      setError('Notice title is required.')
      return
    }
    if (!bodyMarkdown.trim()) {
      setError('Notice body content is required.')
      return
    }
    if (targetRoles.length === 0) {
      setError('At least one target role must be selected.')
      return
    }
    if (isTeacher && targetClasses.length === 0) {
      setError('Teachers must target at least one assigned class.')
      return
    }
    if (!publishAt) {
      setError('Publication date and time is required.')
      return
    }
    if (!hasNoExpiry && expireAt && new Date(publishAt) > new Date(expireAt)) {
      setError('Expiry date must be on or after publication date.')
      return
    }

    try {
      setIsSubmitting(true)
      setError(null)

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

      onSuccess()
      onClose()
    } catch (err) {
      const respData = err?.response?.data
      if (typeof respData === 'object' && respData !== null) {
        const msg = Object.entries(respData)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`)
          .join(' | ')
        setError(msg || 'Failed to save notice.')
      } else {
        setError(err?.message || 'Failed to save notice.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  const isScheduled = publishAt && new Date(publishAt) > new Date()

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-3xl w-full p-6 shadow-xl border border-slate-100 space-y-5 max-h-[92vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              {notice ? 'Edit Notice' : 'Create Notice'}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Broadcast announcements with audience targeting, markdown body, and attachments.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700">
            {error}
          </div>
        )}

        {/* Scrollable Form Body */}
        <div className="flex-1 overflow-y-auto pr-2 space-y-4">
          {/* Title */}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Notice Title <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              maxLength={200}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Annual Sports Meet 2026 Schedule"
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 outline-none transition"
            />
          </div>

          {/* Body Markdown with Live Preview Tabs */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold text-slate-700">
                Body Content (Markdown) <span className="text-red-500">*</span>
              </label>
              <div className="flex items-center space-x-1 bg-slate-100 p-0.5 rounded-lg text-xs font-medium">
                <button
                  type="button"
                  onClick={() => setActiveTab('write')}
                  className={`px-2.5 py-1 rounded-md transition ${
                    activeTab === 'write' ? 'bg-white text-indigo-600 shadow-2xs font-semibold' : 'text-slate-600'
                  }`}
                >
                  Edit
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab('preview')}
                  className={`px-2.5 py-1 rounded-md transition ${
                    activeTab === 'preview' ? 'bg-white text-indigo-600 shadow-2xs font-semibold' : 'text-slate-600'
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
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl font-mono text-slate-800 focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 outline-none transition resize-y"
              />
            ) : (
              <div className="min-h-[160px] p-3 border border-slate-200 rounded-xl bg-slate-50/50 max-h-64 overflow-y-auto">
                {bodyMarkdown.trim() ? (
                  <MarkdownRenderer content={bodyMarkdown} />
                ) : (
                  <span className="text-xs text-slate-400 italic">No content to preview yet.</span>
                )}
              </div>
            )}
          </div>

          {/* Target Audience Roles */}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Target Audience Roles <span className="text-red-500">*</span>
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
                        ? 'bg-indigo-600 text-white border-indigo-600 shadow-xs'
                        : 'bg-white text-slate-600 border-slate-200 hover:border-slate-300'
                    }`}
                  >
                    {r.label}
                  </button>
                )
              })}
            </div>
            {isTeacher && (
              <p className="text-[11px] text-slate-400 mt-1">
                Teachers may only publish to Students, Parents, or Teachers in their assigned classes.
              </p>
            )}
          </div>

          {/* Target Classes (M2M) */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold text-slate-700">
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
                isClassTargetingDisabled ? 'bg-slate-50 border-slate-200 opacity-60 pointer-events-none' : 'border-slate-200 bg-white'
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
                        ? 'bg-indigo-50 border-indigo-300 text-indigo-700 font-semibold'
                        : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    {cls.class_name || cls.name}
                  </button>
                )
              })}
              {availableClasses.length === 0 && (
                <span className="text-xs text-slate-400 col-span-3 py-2 text-center">
                  No classes available.
                </span>
              )}
            </div>
          </div>

          {/* Publication Window (publish_at, expire_at) */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Publish Date & Time <span className="text-red-500">*</span>
              </label>
              <input
                type="datetime-local"
                value={publishAt}
                onChange={(e) => setPublishAt(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 outline-none transition"
              />
              <span className="text-[11px] text-slate-400">
                {isScheduled ? 'Will be scheduled for future publication' : 'Will publish immediately'}
              </span>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-xs font-semibold text-slate-700">Expiry Date & Time</label>
                <label className="flex items-center space-x-1.5 cursor-pointer text-xs text-slate-600">
                  <input
                    type="checkbox"
                    checked={hasNoExpiry}
                    onChange={(e) => {
                      setHasNoExpiry(e.target.checked)
                      if (e.target.checked) setExpireAt('')
                    }}
                    className="rounded text-indigo-600 focus:ring-indigo-500"
                  />
                  <span>Never expires</span>
                </label>
              </div>
              <input
                type="datetime-local"
                disabled={hasNoExpiry}
                value={expireAt}
                onChange={(e) => setExpireAt(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 outline-none transition disabled:bg-slate-50 disabled:text-slate-400"
              />
            </div>
          </div>

          {/* Attachments Section */}
          <div className="space-y-2 border-t border-slate-100 pt-3">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-slate-700">
                Attachments (Images / PDFs, max 5 MB each, max 5 total)
              </label>
              <span className="text-[11px] text-slate-400">
                {existingAttachments.length + newFiles.length} / 5 files
              </span>
            </div>

            {/* List existing attachments */}
            {existingAttachments.length > 0 && (
              <div className="space-y-1.5">
                {existingAttachments.map((att) => (
                  <div
                    key={att.id}
                    className="flex items-center justify-between p-2 rounded-xl bg-slate-50 border border-slate-200 text-xs"
                  >
                    <div className="flex items-center space-x-2 truncate">
                      <span>{att.file_type === 'PDF' ? '📄' : '🖼️'}</span>
                      <span className="font-medium text-slate-700 truncate">{att.original_filename}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleRemoveExistingAttachment(att.id)}
                      className="text-red-500 hover:text-red-700 text-xs font-medium ml-2 shrink-0"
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
                    className="flex items-center justify-between p-2 rounded-xl bg-indigo-50/50 border border-indigo-200 text-xs"
                  >
                    <div className="flex items-center space-x-2 truncate">
                      <span>📎</span>
                      <span className="font-medium text-slate-700 truncate">{f.name}</span>
                      <span className="text-[10px] text-slate-400">({(f.size / 1024).toFixed(0)} KB)</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setNewFiles(newFiles.filter((_, i) => i !== idx))}
                      className="text-red-500 hover:text-red-700 text-xs font-medium ml-2 shrink-0"
                    >
                      Remove
                    </button>
                  </div>
                ))}
              </div>
            )}

            {existingAttachments.length + newFiles.length < 5 && (
              <label className="flex items-center justify-center p-3 border-2 border-dashed border-slate-200 hover:border-indigo-400 rounded-xl cursor-pointer text-xs text-slate-600 hover:text-indigo-600 transition">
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
        <div className="border-t border-slate-100 pt-3 flex items-center justify-between">
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className="px-4 py-2 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-xl transition disabled:opacity-50"
          >
            Cancel
          </button>

          <div className="flex items-center space-x-2">
            <button
              type="button"
              disabled={isSubmitting}
              onClick={() => handleSubmit(true)}
              className="px-4 py-2 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-200 rounded-xl transition disabled:opacity-50"
            >
              Save as Draft
            </button>
            <button
              type="button"
              disabled={isSubmitting}
              onClick={() => handleSubmit(false)}
              className="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-xl shadow-xs transition disabled:opacity-50"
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
