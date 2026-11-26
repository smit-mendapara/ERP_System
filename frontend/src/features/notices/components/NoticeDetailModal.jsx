import React from 'react'
import MarkdownRenderer from './MarkdownRenderer'

export default function NoticeDetailModal({ notice, isOpen, onClose }) {
  if (!isOpen || !notice) return null

  const effectiveStatus = notice.effective_status || notice.status

  const getStatusBadge = (status) => {
    switch (status) {
      case 'PUBLISHED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-primary/10 text-primary border border-primary/30">Published</span>
      case 'SCHEDULED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">Scheduled</span>
      case 'DRAFT':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-muted text-foreground border border-border">Draft</span>
      case 'EXPIRED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">Expired</span>
      default:
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-muted text-foreground">{status}</span>
    }
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-2xl max-w-2xl w-full p-6 shadow-xl border border-border space-y-5 max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-start justify-between border-b border-border pb-4">
          <div className="space-y-1.5 pr-4">
            <div className="flex items-center gap-2 flex-wrap">
              {getStatusBadge(effectiveStatus)}
              {notice.is_edited && (
                <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-primary/10 text-primary border border-primary/30">
                  Edited
                </span>
              )}
              <span className="text-xs text-muted-foreground">
                {new Date(notice.publish_at).toLocaleDateString(undefined, {
                  year: 'numeric',
                  month: 'short',
                  day: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit',
                })}
              </span>
            </div>
            <h2 className="text-xl font-bold text-foreground leading-snug">{notice.title}</h2>
            <div className="text-xs text-muted-foreground">
              Published by <span className="font-semibold text-foreground">{notice.author_name || 'School Administration'}</span>
              {notice.edited_at && notice.last_edited_by_name && (
                <span> • Last edited by {notice.last_edited_by_name} on {new Date(notice.edited_at).toLocaleDateString()}</span>
              )}
            </div>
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

        {/* Metadata Badges */}
        <div className="flex flex-wrap items-center gap-2 bg-muted/50 p-3 rounded-xl border border-border text-xs">
          <span className="font-semibold text-muted-foreground">Target Audience:</span>
          {notice.target_roles?.map((role) => (
            <span key={role} className="px-2 py-0.5 rounded-md bg-background border border-border font-medium text-foreground">
              {role}
            </span>
          ))}

          {notice.target_classes_detail && notice.target_classes_detail.length > 0 && (
            <>
              <span className="text-muted-foreground/70 ml-1">|</span>
              <span className="font-semibold text-muted-foreground ml-1">Classes:</span>
              {notice.target_classes_detail.map((c) => (
                <span key={c.id} className="px-2 py-0.5 rounded-md bg-background border border-border font-medium text-foreground">
                  {c.class_name}
                </span>
              ))}
            </>
          )}

          {notice.expire_at ? (
            <span className="text-muted-foreground ml-auto">
              Expires: {new Date(notice.expire_at).toLocaleDateString()}
            </span>
          ) : (
            <span className="text-muted-foreground ml-auto">Never expires</span>
          )}
        </div>

        {/* Markdown Body (Scrollable) */}
        <div className="flex-1 overflow-y-auto pr-2 py-2">
          <MarkdownRenderer content={notice.body_markdown} />
        </div>

        {/* Attachments */}
        {notice.attachments && notice.attachments.length > 0 && (
          <div className="border-t border-border pt-4 space-y-2">
            <h4 className="text-xs font-bold text-foreground uppercase tracking-wider">
              Attachments ({notice.attachments.length})
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {notice.attachments.map((att) => (
                <a
                  key={att.id}
                  href={att.download_url || att.file}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center justify-between p-2.5 rounded-xl border border-border hover:border-primary/30 hover:bg-primary/10/30 transition text-xs group"
                >
                  <div className="flex items-center space-x-2 truncate">
                    <span className="text-lg">
                      {att.file_type === 'PDF' ? '📄' : '🖼️'}
                    </span>
                    <span className="font-medium text-foreground truncate group-hover:text-primary">
                      {att.original_filename}
                    </span>
                  </div>
                  <svg className="w-4 h-4 text-muted-foreground group-hover:text-primary shrink-0 ml-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                  </svg>
                </a>
              ))}
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="border-t border-border pt-3 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold text-foreground bg-muted hover:bg-muted rounded-xl transition"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
