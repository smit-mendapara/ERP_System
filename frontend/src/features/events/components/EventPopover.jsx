import React from 'react'
import { CATEGORY_COLORS } from '../constants'

export default function EventPopover({
  item,
  anchorEl,
  onClose,
  onOpenDetails,
}) {
  if (!item) return null

  const isHoliday = item.source === 'holiday'
  const isCancelled = item.status === 'CANCELLED'
  const categoryStyle = isCancelled
    ? { bg: 'bg-muted text-muted-foreground border-border', dot: 'bg-slate-400', badge: 'bg-muted text-muted-foreground' }
    : CATEGORY_COLORS[item.category] || CATEGORY_COLORS.OTHER

  const sDate = new Date(item.start_at)
  const eDate = item.end_at ? new Date(item.end_at) : sDate

  const dateStr = sDate.toLocaleDateString(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })

  const timeStr = item.is_all_day
    ? 'All Day'
    : `${sDate.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} - ${eDate.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
      <div className="bg-background rounded-xl shadow-xl border border-border max-w-sm w-full p-5 relative animate-in fade-in zoom-in-95 duration-100">
        <button
          onClick={onClose}
          className="absolute top-3 right-3 text-muted-foreground hover:text-muted-foreground rounded-full h-7 w-7 flex items-center justify-center hover:bg-muted transition-colors"
        >
          ✕
        </button>

        <div className="flex items-center gap-2 mb-2">
          <span className={`h-2.5 w-2.5 rounded-full ${categoryStyle.dot}`} />
          <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${categoryStyle.badge}`}>
            {item.category}
          </span>
          {isCancelled && (
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-700 border border-rose-200">
              CANCELLED
            </span>
          )}
        </div>

        <h3 className={`text-base font-bold mb-2 ${isCancelled ? 'line-through text-muted-foreground' : 'text-foreground'}`}>
          {item.title}
        </h3>

        <div className="space-y-1 text-xs text-muted-foreground mb-4 bg-muted/50 p-2.5 rounded-lg border border-border">
          <div className="flex items-center gap-2">
            <span>📅</span>
            <span>{dateStr}</span>
          </div>
          <div className="flex items-center gap-2">
            <span>🕒</span>
            <span>{timeStr}</span>
          </div>
          {item.location && (
            <div className="flex items-center gap-2">
              <span>📍</span>
              <span className="truncate">{item.location}</span>
            </div>
          )}
        </div>

        {isHoliday ? (
          <div className="text-xs text-teal-700 bg-teal-50 border border-teal-200 p-2 rounded text-center font-medium">
            Official School Holiday
          </div>
        ) : (
          <div className="flex justify-end gap-2 pt-2 border-t border-border">
            <button
              onClick={onClose}
              className="px-3 py-1.5 text-xs text-muted-foreground hover:text-foreground font-medium rounded-lg hover:bg-muted transition-colors"
            >
              Close
            </button>
            <button
              onClick={() => {
                onClose()
                onOpenDetails(item)
              }}
              className="px-3.5 py-1.5 text-xs font-semibold text-white bg-primary hover:bg-primary/90 rounded-lg shadow-xs transition-colors"
            >
              Open Details →
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
