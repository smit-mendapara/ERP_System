import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { eventsApi } from '../api/eventsApi'
import { CATEGORY_COLORS, EVENT_CATEGORIES } from '../constants'
import EventDetailModal from '../components/EventDetailModal'
import CalendarView from '../components/CalendarView'

import AppSelect from '@/components/ui/AppSelect'
export default function PortalEventsPage({ isEmbedded = false }) {
  const [viewTab, setViewTab] = useState('FEED') // 'FEED' | 'CALENDAR'
  const [categoryFilter, setCategoryFilter] = useState('')
  const [search, setSearch] = useState('')
  const [detailEventId, setDetailEventId] = useState(null)

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['portal-events', categoryFilter, search],
    queryFn: () =>
      eventsApi.getPortalEvents({
        category: categoryFilter || undefined,
        search: search || undefined,
      }),
  })

  const events = data?.results || data || []

  return (
    <div className="space-y-6">
      {/* Page Header */}
      {!isEmbedded && (
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Events & Calendar</h1>
            <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
              Announcements, celebrations, and schedules relevant to you.
            </p>
          </div>

          {/* View Toggle */}
          <div className="inline-flex rounded-lg border border-border p-0.5 bg-muted text-xs font-semibold self-start sm:self-auto">
            <button
              onClick={() => setViewTab('FEED')}
              className={`px-3 py-1.5 rounded-md transition-all ${
                viewTab === 'FEED' ? 'bg-background text-primary shadow-xs' : 'text-muted-foreground'
              }`}
            >
              Feed View
            </button>
            <button
              onClick={() => setViewTab('CALENDAR')}
              className={`px-3 py-1.5 rounded-md transition-all ${
                viewTab === 'CALENDAR' ? 'bg-background text-primary shadow-xs' : 'text-muted-foreground'
              }`}
            >
              Calendar View
            </button>
          </div>
        </div>
      )}

      {isEmbedded && (
        <div className="flex items-center justify-between gap-4">
          <p className="text-xs text-muted-foreground">
            Explore official school events, academic deadlines, and celebrations.
          </p>
          <div className="inline-flex rounded-lg border border-border p-0.5 bg-muted text-xs font-semibold self-start sm:self-auto">
            <button
              onClick={() => setViewTab('FEED')}
              className={`px-3 py-1.5 rounded-md transition-all ${
                viewTab === 'FEED' ? 'bg-background text-primary shadow-xs' : 'text-muted-foreground'
              }`}
            >
              Feed View
            </button>
            <button
              onClick={() => setViewTab('CALENDAR')}
              className={`px-3 py-1.5 rounded-md transition-all ${
                viewTab === 'CALENDAR' ? 'bg-background text-primary shadow-xs' : 'text-muted-foreground'
              }`}
            >
              Calendar View
            </button>
          </div>
        </div>
      )}

      {viewTab === 'CALENDAR' ? (
        <CalendarView />
      ) : (
        <>
          {/* Filters Bar */}
          <div className="bg-background rounded-xl border border-border p-4 shadow-xs flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <AppSelect
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="text-xs p-2.5 rounded-lg border border-border bg-background text-foreground outline-none"
        >
          <option value="">All Categories</option>
          {EVENT_CATEGORIES.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </AppSelect>

        <input
          type="text"
          placeholder="Search events..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="text-xs p-2.5 rounded-lg border border-border w-full sm:w-64 outline-none"
        />
      </div>

      {/* Events List / Cards */}
      {isLoading ? (
        <div className="bg-background rounded-xl border border-border p-16 text-center text-muted-foreground">
          <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2" />
          <p className="text-xs">Loading events...</p>
        </div>
      ) : isError ? (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl p-8 text-center text-sm">
          Failed to load events.
          <button onClick={() => refetch()} className="ml-2 underline font-semibold">
            Retry
          </button>
        </div>
      ) : events.length === 0 ? (
        <div className="bg-background rounded-xl border border-border p-16 text-center text-muted-foreground">
          <p className="text-base font-semibold text-foreground">No events found.</p>
          <p className="text-xs text-muted-foreground mt-1">There are no upcoming events matching your criteria.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {events.map((evt) => {
            const categoryStyle = CATEGORY_COLORS[evt.category] || CATEGORY_COLORS.OTHER
            const isCancelled = evt.is_cancelled || evt.status === 'CANCELLED'

            return (
              <div
                key={evt.id}
                onClick={() => setDetailEventId(evt.id)}
                className={`bg-background rounded-xl border border-border p-5 shadow-xs hover:shadow-md transition-all cursor-pointer flex flex-col justify-between gap-4 ${
                  isCancelled ? 'opacity-75' : ''
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className={`px-2 py-0.5 rounded text-[11px] font-semibold border ${categoryStyle.badge}`}>
                      {evt.category}
                    </span>

                    {isCancelled && (
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-700 border border-rose-200">
                        CANCELLED
                      </span>
                    )}
                  </div>

                  <h3 className={`text-base font-bold mb-2 ${isCancelled ? 'line-through text-muted-foreground' : 'text-foreground'}`}>
                    {evt.title}
                  </h3>

                  <div className="space-y-1 text-xs text-muted-foreground">
                    <div className="flex items-center gap-1.5">
                      <span>📅</span>
                      <span>
                        {new Date(evt.start_at).toLocaleDateString([], {
                          month: 'short',
                          day: 'numeric',
                          year: 'numeric',
                        })}
                      </span>
                    </div>

                    <div className="flex items-center gap-1.5">
                      <span>🕒</span>
                      <span>
                        {evt.is_all_day
                          ? 'All Day'
                          : `${new Date(evt.start_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} - ${new Date(evt.end_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`}
                      </span>
                    </div>

                    {evt.location && (
                      <div className="flex items-center gap-1.5 truncate">
                        <span>📍</span>
                        <span className="truncate">{evt.location}</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="pt-3 border-t border-border flex items-center justify-between text-xs text-muted-foreground">
                  <span>{evt.attachment_count > 0 ? `📎 ${evt.attachment_count} files` : ''}</span>
                  <span className="font-semibold text-primary hover:text-primary">
                    Details →
                  </span>
                </div>
              </div>
            )
          })}
        </div>
      )}
        </>
      )}

      {/* Detail Modal */}
      {detailEventId && (
        <EventDetailModal
          eventId={detailEventId}
          isManagement={false}
          onClose={() => setDetailEventId(null)}
        />
      )}
    </div>
  )
}
