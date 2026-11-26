import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { eventsApi } from '../api/eventsApi'
import { CATEGORY_COLORS } from '../constants'
import CalendarMonthView from './CalendarMonthView'
import EventPopover from './EventPopover'
import EventDetailModal from './EventDetailModal'

export default function CalendarView({ onOpenEditModal }) {
  const [currentDate, setCurrentDate] = useState(new Date())
  const [selectedItem, setSelectedItem] = useState(null)
  const [detailEventId, setDetailEventId] = useState(null)

  // Compute monthly date range (including trailing and leading days of adjacent months)
  const year = currentDate.getFullYear()
  const month = currentDate.getMonth()
  const dateFrom = new Date(year, month - 1, 20)
  const dateTo = new Date(year, month + 1, 15)

  // Fetch calendar items from backend aggregator
  const { data: calendarItems = [], isLoading, isError, refetch } = useQuery({
    queryKey: ['calendar-items', dateFrom.toISOString(), dateTo.toISOString()],
    queryFn: () =>
      eventsApi.getCalendarItems({
        from: dateFrom.toISOString(),
        to: dateTo.toISOString(),
      }),
  })

  // Navigation handlers
  const handlePrev = () => {
    const next = new Date(currentDate)
    next.setMonth(next.getMonth() - 1)
    setCurrentDate(next)
  }

  const handleNext = () => {
    const next = new Date(currentDate)
    next.setMonth(next.getMonth() + 1)
    setCurrentDate(next)
  }

  const handleToday = () => {
    setCurrentDate(new Date())
  }

  const monthYearLabel = currentDate.toLocaleDateString(undefined, {
    month: 'long',
    year: 'numeric',
  })

  return (
    <div className="space-y-4">
      {/* Top Bar: Nav Controls (Today button + Prev / Next chevrons + Month Year Heading) */}
      <div className="bg-background rounded-xl border border-border p-4 shadow-xs flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2.5">
          {/* Standalone Today button */}
          <button
            type="button"
            onClick={handleToday}
            className="px-3 py-1.5 text-xs font-semibold text-foreground bg-background border border-border rounded-lg hover:bg-muted/50 hover:border-slate-400 shadow-2xs transition-all"
          >
            Today
          </button>

          {/* Dedicated Prev / Next stepper controls */}
          <div className="flex items-center border border-border rounded-lg overflow-hidden bg-background shadow-2xs">
            <button
              type="button"
              onClick={handlePrev}
              className="p-1.5 px-2.5 hover:bg-muted/50 text-muted-foreground border-r border-border transition-colors"
              title="Previous Month"
              aria-label="Previous Month"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </button>
            <button
              type="button"
              onClick={handleNext}
              className="p-1.5 px-2.5 hover:bg-muted/50 text-muted-foreground transition-colors"
              title="Next Month"
              aria-label="Next Month"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </div>

          <h2 className="text-base sm:text-lg font-bold text-foreground ml-1.5">
            {monthYearLabel}
          </h2>
        </div>

        {/* Category Legend */}
        <div className="flex items-center gap-3 flex-wrap text-xs text-muted-foreground">
          <span className="font-semibold text-muted-foreground uppercase text-[10px] tracking-wider">
            Legend:
          </span>
          {Object.entries(CATEGORY_COLORS).map(([cat, style]) => (
            <div key={cat} className="flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-full ${style.dot}`} />
              <span className="capitalize text-foreground text-xs">{cat.toLowerCase()}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Main Month View Area */}
      {isLoading ? (
        <div className="bg-background rounded-xl border border-border p-16 text-center text-muted-foreground">
          <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2" />
          <p className="text-xs">Loading calendar events...</p>
        </div>
      ) : isError ? (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl p-8 text-center text-sm">
          Failed to load calendar events.
          <button
            onClick={() => refetch()}
            className="ml-3 underline font-semibold text-rose-800"
          >
            Retry
          </button>
        </div>
      ) : (
        <CalendarMonthView
          currentDate={currentDate}
          items={calendarItems}
          onItemClick={(item) => setSelectedItem(item)}
        />
      )}

      {/* Popover on Event Click */}
      {selectedItem && (
        <EventPopover
          item={selectedItem}
          onClose={() => setSelectedItem(null)}
          onOpenDetails={(item) => {
            const rawId = item.id.replace('event:', '')
            setDetailEventId(rawId)
          }}
        />
      )}

      {/* Detail Modal */}
      {detailEventId && (
        <EventDetailModal
          eventId={detailEventId}
          onClose={() => setDetailEventId(null)}
          onEdit={() => {
            const id = detailEventId
            setDetailEventId(null)
            if (onOpenEditModal) onOpenEditModal(id)
          }}
        />
      )}
    </div>
  )
}
