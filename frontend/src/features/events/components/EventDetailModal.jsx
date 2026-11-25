import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { eventsApi } from '../api/eventsApi'
import { CATEGORY_COLORS } from '../constants'
import MarkdownRenderer from '../../notices/components/MarkdownRenderer'

export default function EventDetailModal({
  eventId,
  onClose,
  onEdit,
  onCancelClick,
  onDeleteClick,
  isManagement = false,
}) {
  const { data: event, isLoading, isError } = useQuery({
    queryKey: ['event-detail', eventId, isManagement],
    queryFn: () => (isManagement ? eventsApi.getEvent(eventId) : eventsApi.getPortalEvent(eventId)),
    enabled: !!eventId,
  })

  if (!eventId) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-2xl w-full max-h-[90vh] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-start justify-between gap-4 bg-slate-50/50">
          <div>
            <div className="flex items-center gap-2 flex-wrap mb-2">
              {event && (
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
                    CATEGORY_COLORS[event.category]?.badge || 'bg-slate-100 text-slate-700'
                  }`}
                >
                  {event.category}
                </span>
              )}

              {event?.status === 'DRAFT' && (
                <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-amber-100 text-amber-800 border border-amber-200">
                  DRAFT
                </span>
              )}

              {event?.is_cancelled && (
                <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-rose-100 text-rose-800 border border-rose-200">
                  CANCELLED
                </span>
              )}

              {event?.is_edited && (
                <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-100 text-slate-600 border border-slate-200">
                  Edited
                </span>
              )}
            </div>

            <h2 className={`text-lg sm:text-xl font-bold ${event?.is_cancelled ? 'line-through text-slate-500' : 'text-slate-900'}`}>
              {event?.title || 'Event Details'}
            </h2>
          </div>

          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 rounded-full h-8 w-8 flex items-center justify-center hover:bg-slate-100 transition-colors shrink-0"
          >
            ✕
          </button>
        </div>

        {/* Content Body */}
        <div className="p-6 overflow-y-auto space-y-5 flex-1">
          {isLoading ? (
            <div className="py-12 text-center text-slate-400">
              <div className="inline-block animate-spin h-6 w-6 border-2 border-indigo-600 border-t-transparent rounded-full mb-2" />
              <p className="text-xs">Loading event details...</p>
            </div>
          ) : isError || !event ? (
            <div className="py-8 text-center text-rose-600 text-sm">
              Failed to load event details or event is no longer available.
            </div>
          ) : (
            <>
              {/* Cancellation Banner */}
              {event.is_cancelled && (
                <div className="p-3.5 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-800 space-y-1">
                  <div className="font-bold uppercase tracking-wider flex items-center gap-1.5 text-rose-900">
                    <span>⚠️</span> Event Cancelled
                  </div>
                  <p>
                    <span className="font-semibold">Reason:</span> {event.cancel_reason || 'No reason provided.'}
                  </p>
                </div>
              )}

              {/* Event Info Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs bg-slate-50 p-3.5 rounded-xl border border-slate-100">
                <div>
                  <span className="text-slate-400 block font-medium">Start Date & Time</span>
                  <span className="font-semibold text-slate-800">
                    {new Date(event.start_at).toLocaleString([], {
                      dateStyle: 'medium',
                      timeStyle: event.is_all_day ? undefined : 'short',
                    })}{' '}
                    {event.is_all_day && '(All Day)'}
                  </span>
                </div>

                <div>
                  <span className="text-slate-400 block font-medium">End Date & Time</span>
                  <span className="font-semibold text-slate-800">
                    {new Date(event.end_at).toLocaleString([], {
                      dateStyle: 'medium',
                      timeStyle: event.is_all_day ? undefined : 'short',
                    })}
                  </span>
                </div>

                {event.location && (
                  <div>
                    <span className="text-slate-400 block font-medium">Location</span>
                    <span className="font-semibold text-slate-800">📍 {event.location}</span>
                  </div>
                )}

                {event.author_name && (
                  <div>
                    <span className="text-slate-400 block font-medium">Organized By</span>
                    <span className="font-semibold text-slate-800">{event.author_name}</span>
                  </div>
                )}
              </div>

              {/* Audience Targeting (if management) */}
              {isManagement && (
                <div className="text-xs space-y-1 bg-slate-50/50 p-3 rounded-lg border border-slate-100">
                  <div className="text-slate-400 font-semibold uppercase text-[10px] tracking-wider">
                    Audience Targeting
                  </div>
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span className="text-slate-500">Roles:</span>
                    {event.audience_roles?.map((r) => (
                      <span key={r} className="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-medium text-[11px]">
                        {r}
                      </span>
                    ))}
                  </div>
                  {event.audience_classes && event.audience_classes.length > 0 && (
                    <div className="flex items-center gap-1.5 flex-wrap mt-1">
                      <span className="text-slate-500">Classes:</span>
                      {event.audience_classes.map((c) => (
                        <span key={c.id} className="px-2 py-0.5 rounded bg-slate-200 text-slate-700 font-medium text-[11px]">
                          {c.name || c.class_grade_name}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Description Markdown */}
              {event.description_markdown ? (
                <div className="prose prose-sm max-w-none text-slate-800 border-t border-slate-100 pt-4">
                  <MarkdownRenderer content={event.description_markdown} />
                </div>
              ) : (
                <p className="text-xs text-slate-400 italic">No description provided for this event.</p>
              )}

              {/* Attachments Section */}
              {event.attachments && event.attachments.length > 0 && (
                <div className="border-t border-slate-100 pt-4 space-y-2">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                    Attachments ({event.attachments.length})
                  </h4>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {event.attachments.map((att) => (
                      <a
                        key={att.id}
                        href={att.file_url || att.file}
                        target="_blank"
                        rel="noreferrer"
                        className="p-2.5 rounded-lg border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50/30 transition-all flex items-center justify-between gap-2 group"
                      >
                        <div className="flex items-center gap-2 truncate">
                          <span className="text-base">{att.file_type === 'PDF' ? '📄' : '🖼️'}</span>
                          <span className="text-xs font-medium text-slate-800 group-hover:text-indigo-600 truncate">
                            {att.original_filename}
                          </span>
                        </div>
                        <span className="text-[10px] text-indigo-600 font-semibold shrink-0">
                          Download ↓
                        </span>
                      </a>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer Actions */}
        <div className="p-4 border-t border-slate-100 bg-slate-50/50 flex items-center justify-between gap-2">
          {isManagement && event && (
            <div className="flex items-center gap-2">
              {!event.is_cancelled && (
                <button
                  type="button"
                  onClick={() => {
                    onClose()
                    if (onCancelClick) onCancelClick(event)
                  }}
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 transition-colors"
                >
                  Cancel Event
                </button>
              )}

              <button
                type="button"
                onClick={() => {
                  onClose()
                  if (onDeleteClick) onDeleteClick(event)
                }}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-rose-600 hover:bg-slate-100 transition-colors"
              >
                Delete
              </button>
            </div>
          )}

          <div className="flex items-center gap-2 ml-auto">
            {isManagement && event && (
              <button
                type="button"
                onClick={() => {
                  onClose()
                  if (onEdit) onEdit(event.id)
                }}
                className="px-4 py-2 rounded-lg text-xs font-semibold text-indigo-700 bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 transition-colors"
              >
                Edit Event
              </button>
            )}

            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-lg text-xs font-semibold text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
