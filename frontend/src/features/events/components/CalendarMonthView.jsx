import React from 'react'
import { CATEGORY_COLORS } from '../constants'

export default function CalendarMonthView({
  currentDate,
  items,
  onItemClick,
}) {
  const year = currentDate.getFullYear()
  const month = currentDate.getMonth()

  // First day of month
  const firstDayOfMonth = new Date(year, month, 1)
  const startingDayOfWeek = firstDayOfMonth.getDay() // 0 = Sunday

  // Days in month
  const daysInMonth = new Date(year, month + 1, 0).getDate()

  // Previous month padding
  const prevMonthDays = new Date(year, month, 0).getDate()
  const calendarCells = []

  // Prepend trailing days of previous month
  for (let i = startingDayOfWeek - 1; i >= 0; i--) {
    const d = new Date(year, month - 1, prevMonthDays - i)
    calendarCells.push({ date: d, isCurrentMonth: false })
  }

  // Current month days
  for (let i = 1; i <= daysInMonth; i++) {
    const d = new Date(year, month, i)
    calendarCells.push({ date: d, isCurrentMonth: true })
  }

  // Trailing days for next month to complete 5 or 6 weeks (multiple of 7)
  const remaining = (7 - (calendarCells.length % 7)) % 7
  for (let i = 1; i <= remaining; i++) {
    const d = new Date(year, month + 1, i)
    calendarCells.push({ date: d, isCurrentMonth: false })
  }

  const today = new Date()
  const isToday = (d) =>
    d.getDate() === today.getDate() &&
    d.getMonth() === today.getMonth() &&
    d.getFullYear() === today.getFullYear()

  // Group items by date string (YYYY-MM-DD)
  const itemsByDate = {}
  items.forEach((item) => {
    if (!item.start_at) return
    const sDate = new Date(item.start_at)
    const eDate = item.end_at ? new Date(item.end_at) : sDate

    // Loop through days from sDate to eDate
    let curr = new Date(sDate.getFullYear(), sDate.getMonth(), sDate.getDate())
    const endLimit = new Date(eDate.getFullYear(), eDate.getMonth(), eDate.getDate())

    while (curr <= endLimit) {
      const key = `${curr.getFullYear()}-${String(curr.getMonth() + 1).padStart(2, '0')}-${String(curr.getDate()).padStart(2, '0')}`
      if (!itemsByDate[key]) itemsByDate[key] = []
      itemsByDate[key].push(item)
      curr.setDate(curr.getDate() + 1)
    }
  })

  const dayHeaders = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

  return (
    <div className="bg-background rounded-xl border border-border shadow-sm overflow-hidden">
      {/* Header row */}
      <div className="grid grid-cols-7 border-b border-border bg-muted/50 text-center text-xs font-semibold text-muted-foreground">
        {dayHeaders.map((dh) => (
          <div key={dh} className="py-2.5">
            {dh}
          </div>
        ))}
      </div>

      {/* Grid cells */}
      <div className="grid grid-cols-7 divide-x divide-y divide-slate-100 min-h-[560px]">
        {calendarCells.map((cell, idx) => {
          const dateKey = `${cell.date.getFullYear()}-${String(cell.date.getMonth() + 1).padStart(2, '0')}-${String(cell.date.getDate()).padStart(2, '0')}`
          const cellItems = itemsByDate[dateKey] || []
          const isCellPast = cell.date < new Date(today.getFullYear(), today.getMonth(), today.getDate())

          return (
            <div
              key={idx}
              className={`p-1.5 min-h-[100px] flex flex-col transition-colors ${
                !cell.isCurrentMonth
                  ? 'bg-muted/50 text-muted-foreground'
                  : 'bg-background text-foreground hover:bg-muted/50'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span
                  className={`text-xs font-medium inline-flex items-center justify-center h-6 w-6 rounded-full ${
                    isToday(cell.date)
                      ? 'bg-primary text-white font-bold'
                      : cell.isCurrentMonth
                      ? 'text-foreground'
                      : 'text-muted-foreground'
                  }`}
                >
                  {cell.date.getDate()}
                </span>
                {cellItems.length > 2 && (
                  <span className="text-[10px] text-muted-foreground font-mono">
                    {cellItems.length}
                  </span>
                )}
              </div>

              {/* Items in day */}
              <div className="space-y-1 overflow-y-auto max-h-[85px] pr-0.5">
                {cellItems.slice(0, 3).map((item) => {
                  const isHoliday = item.source === 'holiday'
                  const isCancelled = item.status === 'CANCELLED'
                  const categoryStyle = isCancelled
                    ? { bg: 'bg-muted text-muted-foreground border-border', dot: 'bg-slate-400' }
                    : CATEGORY_COLORS[item.category] || CATEGORY_COLORS.OTHER

                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={(e) => onItemClick(item, e.currentTarget)}
                      className={`w-full text-left px-1.5 py-0.5 rounded text-[11px] leading-tight truncate border flex items-center gap-1 transition-all hover:shadow-xs ${
                        categoryStyle.bg
                      } ${isCancelled ? 'line-through opacity-70' : ''} ${
                        isCellPast && !isCancelled ? 'opacity-85' : ''
                      }`}
                    >
                      <span className={`h-1.5 w-1.5 rounded-full shrink-0 ${categoryStyle.dot}`} />
                      <span className="truncate font-medium">{item.title}</span>
                      {isCancelled && (
                        <span className="text-[9px] uppercase tracking-wider font-bold text-rose-600 ml-auto shrink-0">
                          Cancelled
                        </span>
                      )}
                    </button>
                  )
                })}

                {cellItems.length > 3 && (
                  <button
                    type="button"
                    onClick={(e) => onItemClick(cellItems[3], e.currentTarget)}
                    className="text-[10px] text-primary hover:text-primary font-medium px-1 block text-left"
                  >
                    +{cellItems.length - 3} more
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
