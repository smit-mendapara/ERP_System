import React from 'react'
import MarkdownRenderer from './MarkdownRenderer'

export default function NoticeDetailModal({ notice, isOpen, onClose }) {
  if (!isOpen || !notice) return null

  const effectiveStatus = notice.effective_status || notice.status

  const getStatusBadge = (status) => {
    switch (status) {
      case 'PUBLISHED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">Published</span>
      case 'SCHEDULED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">Scheduled</span>
      case 'DRAFT':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">Draft</span>
      case 'EXPIRED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">Expired</span>
      default:
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700">{status}</span>
    }
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-2xl w-full p-6 shadow-xl border border-slate-100 space-y-5 max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-start justify-between border-b border-slate-100 pb-4">
          <div className="space-y-1.5 pr-4">
            <div className="flex items-center gap-2 flex-wrap">
              {getStatusBadge(effectiveStatus)}
              {notice.is_edited && (
                <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-indigo-50 text-indigo-700 border border-indigo-200">
                  Edited
                </span>
              )}
              <span className="text-xs text-slate-400">
                {new Date(notice.publish_at).toLocaleDateString(undefined, {
                  year: 'numeric',
                  month: 'short',
                  day: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit',
                })}
              </span>
            </div>
            <h2 className="text-xl font-bold text-slate-900 leading-snug">{notice.title}</h2>
            <div className="text-xs text-slate-500">
              Published by <span className="font-semibold text-slate-700">{notice.author_name || 'School Administration'}</span>
              {notice.edited_at && notice.last_edited_by_name && (
                <span> • Last edited by {notice.last_edited_by_name} on {new Date(notice.edited_at).toLocaleDateString()}</span>
              )}
            </div>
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

        {/* Metadata Badges */}
        <div className="flex flex-wrap items-center gap-2 bg-slate-50 p-3 rounded-xl border border-slate-100 text-xs">
          <span className="font-semibold text-slate-600">Target Audience:</span>
          {notice.target_roles?.map((role) => (
            <span key={role} className="px-2 py-0.5 rounded-md bg-white border border-slate-200 font-medium text-slate-700">
              {role}
            </span>
          ))}

          {notice.target_classes_detail && notice.target_classes_detail.length > 0 && (
            <>
              <span className="text-slate-300 ml-1">|</span>
              <span className="font-semibold text-slate-600 ml-1">Classes:</span>
              {notice.target_classes_detail.map((c) => (
                <span key={c.id} className="px-2 py-0.5 rounded-md bg-white border border-slate-200 font-medium text-slate-700">
                  {c.class_name}
                </span>
              ))}
            </>
          )}

          {notice.expire_at ? (
            <span className="text-slate-400 ml-auto">
              Expires: {new Date(notice.expire_at).toLocaleDateString()}
            </span>
          ) : (
            <span className="text-slate-400 ml-auto">Never expires</span>
          )}
        </div>

        {/* Markdown Body (Scrollable) */}
        <div className="flex-1 overflow-y-auto pr-2 py-2">
          <MarkdownRenderer content={notice.body_markdown} />
        </div>

        {/* Attachments */}
        {notice.attachments && notice.attachments.length > 0 && (
          <div className="border-t border-slate-100 pt-4 space-y-2">
            <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider">
              Attachments ({notice.attachments.length})
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {notice.attachments.map((att) => (
                <a
                  key={att.id}
                  href={att.download_url || att.file}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center justify-between p-2.5 rounded-xl border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50/30 transition text-xs group"
                >
                  <div className="flex items-center space-x-2 truncate">
                    <span className="text-lg">
                      {att.file_type === 'PDF' ? '📄' : '🖼️'}
                    </span>
                    <span className="font-medium text-slate-700 truncate group-hover:text-indigo-600">
                      {att.original_filename}
                    </span>
                  </div>
                  <svg className="w-4 h-4 text-slate-400 group-hover:text-indigo-600 shrink-0 ml-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                  </svg>
                </a>
              ))}
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="border-t border-slate-100 pt-3 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-xl transition"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
