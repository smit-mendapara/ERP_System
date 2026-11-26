import React from 'react'
import CalendarView from '../components/CalendarView'

export default function CalendarPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">School Calendar</h1>
        <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
          View all scheduled school events, academic deadlines, meetings, and official holidays.
        </p>
      </div>

      <CalendarView />
    </div>
  )
}
