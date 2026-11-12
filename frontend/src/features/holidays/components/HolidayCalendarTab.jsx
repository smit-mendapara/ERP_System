import { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import holidaysApi from '../api/holidaysApi'
import Button from '../../../components/ui/Button'
import Badge from '../../../components/ui/Badge'

export default function HolidayCalendarTab({
  academicYears = [],
  selectedYearId = '',
  onSelectYear = () => {},
  onSelectHoliday = () => {},
  onAddHolidayOnDate = () => {},
  isSchoolAdmin = true,
}) {
  const today = useMemo(() => new Date(), [])
  const [currentYear, setCurrentYear] = useState(today.getFullYear())
  const [currentMonth, setCurrentMonth] = useState(today.getMonth() + 1) // 1-12

  // Fetch calendar events
  const { data: calendarData, isLoading } = useQuery({
    queryKey: ['holiday-calendar', selectedYearId, currentYear, currentMonth],
    queryFn: () =>
      holidaysApi.getCalendarEvents({
        academic_year: selectedYearId || undefined,
        year: currentYear,
        month: currentMonth,
      }),
  })

  const events = calendarData?.events || []

  // Month navigation
  const handlePrevMonth = () => {
    if (currentMonth === 1) {
      setCurrentMonth(12)
      setCurrentYear((y) => y - 1)
    } else {
      setCurrentMonth((m) => m - 1)
    }
  }

  const handleNextMonth = () => {
    if (currentMonth === 12) {
      setCurrentMonth(1)
      setCurrentYear((y) => y + 1)
    } else {
      setCurrentMonth((m) => m + 1)
    }
  }

  const handleToday = () => {
    setCurrentYear(today.getFullYear())
    setCurrentMonth(today.getMonth() + 1)
  }

  const monthNames = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December',
  ]

  // Build grid of days for current month
  const calendarDays = useMemo(() => {
    const firstDayIndex = new Date(currentYear, currentMonth - 1, 1).getDay() // 0 = Sun
    const totalDaysInMonth = new Date(currentYear, currentMonth, 0).getDate()
    const daysInPrevMonth = new Date(currentYear, currentMonth - 1, 0).getDate()

    const days = []

    // Previous month filler days
    for (let i = firstDayIndex - 1; i >= 0; i--) {
      const dayNum = daysInPrevMonth - i
      const prevMonth = currentMonth === 1 ? 12 : currentMonth - 1
      const prevYear = currentMonth === 1 ? currentYear - 1 : currentYear
      const dateStr = `${prevYear}-${String(prevMonth).padStart(2, '0')}-${String(dayNum).padStart(2, '0')}`
      days.push({
        dateStr,
        dayNum,
        isCurrentMonth: false,
      })
    }

    // Current month days
    for (let i = 1; i <= totalDaysInMonth; i++) {
      const dateStr = `${currentYear}-${String(currentMonth).padStart(2, '0')}-${String(i).padStart(2, '0')}`
      days.push({
        dateStr,
        dayNum: i,
        isCurrentMonth: true,
      })
    }

    // Next month filler days to complete grid (up to 35 or 42)
    const remaining = (7 - (days.length % 7)) % 7
    for (let i = 1; i <= remaining; i++) {
      const nextMonth = currentMonth === 12 ? 1 : currentMonth + 1
      const nextYear = currentMonth === 12 ? currentYear + 1 : currentYear
      const dateStr = `${nextYear}-${String(nextMonth).padStart(2, '0')}-${String(i).padStart(2, '0')}`
      days.push({
        dateStr,
        dayNum: i,
        isCurrentMonth: false,
      })
    }

    return days
  }, [currentYear, currentMonth])

  // Map events to date strings
  const dateToEventsMap = useMemo(() => {
    const map = new Map()
    for (const evt of events) {
      const start = new Date(evt.start_date + 'T00:00:00')
      const end = new Date(evt.end_date + 'T00:00:00')

      for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
        const y = d.getFullYear()
        const m = String(d.getMonth() + 1).padStart(2, '0')
        const day = String(d.getDate()).padStart(2, '0')
        const key = `${y}-${m}-${day}`

        if (!map.has(key)) {
          map.set(key, [])
        }
        map.get(key).push(evt)
      }
    }
    return map
  }, [events])

  const todayStr = useMemo(() => {
    const y = today.getFullYear()
    const m = String(today.getMonth() + 1).padStart(2, '0')
    const d = String(today.getDate()).padStart(2, '0')
    return `${y}-${m}-${d}`
  }, [today])

  return (
    <div className="space-y-4">
      {/* Calendar Header Controls */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <h3 className="text-lg font-bold text-slate-800">
            {monthNames[currentMonth - 1]} {currentYear}
          </h3>
          <div className="flex items-center rounded-lg border border-slate-200 bg-slate-50 p-0.5">
            <button
              onClick={handlePrevMonth}
              className="p-1.5 hover:bg-white rounded-md text-slate-600 transition"
              title="Previous Month"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </button>
            <button
              onClick={handleToday}
              className="px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-white rounded-md transition"
            >
              Today
            </button>
            <button
              onClick={handleNextMonth}
              className="p-1.5 hover:bg-white rounded-md text-slate-600 transition"
              title="Next Month"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </div>
        </div>

        {/* Academic Year Filter */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
            Academic Year:
          </span>
          <select
            value={selectedYearId}
            onChange={(e) => onSelectYear(e.target.value)}
            className="text-xs rounded-lg border border-slate-300 p-2 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Academic Years</option>
            {academicYears.map((y) => (
              <option key={y.id} value={y.id}>
                {y.name} {y.is_active ? '(Active)' : ''}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Calendar Grid */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        {/* Days of Week Header */}
        <div className="grid grid-cols-7 border-b border-slate-200 bg-slate-50 text-center text-xs font-semibold uppercase tracking-wider text-slate-600">
          <div className="py-2.5 text-rose-600">Sun</div>
          <div className="py-2.5">Mon</div>
          <div className="py-2.5">Tue</div>
          <div className="py-2.5">Wed</div>
          <div className="py-2.5">Thu</div>
          <div className="py-2.5">Fri</div>
          <div className="py-2.5 text-indigo-600">Sat</div>
        </div>

        {/* Days Cells */}
        {isLoading ? (
          <div className="py-24 text-center text-slate-500">
            <div className="inline-block animate-spin h-6 w-6 border-2 border-indigo-600 border-t-transparent rounded-full mb-2"></div>
            <p className="text-sm">Loading calendar events...</p>
          </div>
        ) : (
          <div className="grid grid-cols-7 divide-x divide-y divide-slate-100">
            {calendarDays.map((d, idx) => {
              const dayEvents = dateToEventsMap.get(d.dateStr) || []
              const isToday = d.dateStr === todayStr

              return (
                <div
                  key={idx}
                  className={`min-h-28 p-1.5 flex flex-col justify-between transition group ${
                    !d.isCurrentMonth
                      ? 'bg-slate-50/50 text-slate-400'
                      : 'bg-white hover:bg-slate-50/70'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span
                      className={`text-xs font-semibold inline-flex items-center justify-center w-6 h-6 rounded-full ${
                        isToday
                          ? 'bg-indigo-600 text-white font-bold'
                          : d.isCurrentMonth
                          ? 'text-slate-800'
                          : 'text-slate-400'
                      }`}
                    >
                      {d.dayNum}
                    </span>

                    {isSchoolAdmin && d.isCurrentMonth && (
                      <button
                        onClick={() => onAddHolidayOnDate(d.dateStr)}
                        title="Add Holiday on this date"
                        className="opacity-0 group-hover:opacity-100 p-1 text-slate-400 hover:text-indigo-600 transition"
                      >
                        <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                        </svg>
                      </button>
                    )}
                  </div>

                  {/* Holidays on this day */}
                  <div className="space-y-1 overflow-y-auto max-h-24">
                    {dayEvents.map((evt) => {
                      const isMulti = evt.start_date !== evt.end_date
                      const isStart = evt.start_date === d.dateStr
                      const isEnd = evt.end_date === d.dateStr

                      return (
                        <div
                          key={evt.id}
                          onClick={() => onSelectHoliday(evt)}
                          title={`${evt.name} (${evt.category_name}) - Click to view/edit`}
                          className={`cursor-pointer text-[11px] font-medium p-1 rounded-md border transition leading-tight ${
                            evt.is_active
                              ? 'bg-indigo-50 border-indigo-200 text-indigo-900 hover:bg-indigo-100 hover:border-indigo-300'
                              : 'bg-slate-100 border-slate-200 text-slate-600 opacity-60'
                          }`}
                        >
                          <div className="truncate font-semibold flex items-center gap-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-indigo-600 shrink-0"></span>
                            {evt.name}
                          </div>
                          {isMulti && (
                            <div className="text-[9px] text-indigo-600 truncate">
                              {isStart ? 'Start' : isEnd ? 'End' : `${evt.duration_days} days`}
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Legend & Stats */}
      <div className="bg-white p-3 rounded-xl border border-slate-200 shadow-xs flex flex-wrap items-center justify-between text-xs text-slate-600 gap-3">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-sm bg-indigo-100 border border-indigo-300"></span>
            <span>Active Holiday</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-sm bg-slate-100 border border-slate-300"></span>
            <span>Inactive Holiday</span>
          </div>
        </div>

        <div>
          Total Holidays this month:{' '}
          <strong className="text-slate-900">{events.length}</strong>
        </div>
      </div>
    </div>
  )
}

