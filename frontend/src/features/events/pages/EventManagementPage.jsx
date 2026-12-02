import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { eventsApi } from '../api/eventsApi'
import { CATEGORY_COLORS, EVENT_CATEGORIES } from '../constants'
import EventFormModal from '../components/EventFormModal'
import EventDetailModal from '../components/EventDetailModal'
import CancelEventModal from '../components/CancelEventModal'
import DeleteEventModal from '../components/DeleteEventModal'
import CalendarView from '../components/CalendarView'
import PortalEventsPage from './PortalEventsPage'
import AppSelect from '@/components/ui/AppSelect'

export default function EventManagementPage() {
  const queryClient = useQueryClient()

  // State
  const [activeSection, setActiveSection] = useState('SCHOOL_EVENTS') // 'SCHOOL_EVENTS' | 'MANAGE_EVENTS'
  const [viewTab, setViewTab] = useState('TABLE') // 'TABLE' | 'CALENDAR'
  const [statusFilter, setStatusFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  // Modals state
  const [formModalOpen, setFormModalOpen] = useState(false)
  const [editingEventId, setEditingEventId] = useState(null)
  const [detailEventId, setDetailEventId] = useState(null)
  const [eventToCancel, setEventToCancel] = useState(null)
  const [eventToDelete, setEventToDelete] = useState(null)

  // Fetch events
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['events-list', statusFilter, categoryFilter, search, page],
    queryFn: () =>
      eventsApi.getEvents({
        status: statusFilter || undefined,
        category: categoryFilter || undefined,
        search: search || undefined,
        page,
      }),
  })

  // Cancel mutation
  const cancelMutation = useMutation({
    mutationFn: ({ id, reason }) => eventsApi.cancelEvent(id, reason),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['events-list'] })
      queryClient.invalidateQueries({ queryKey: ['calendar-items'] })
      setEventToCancel(null)
    },
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id) => eventsApi.deleteEvent(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['events-list'] })
      queryClient.invalidateQueries({ queryKey: ['calendar-items'] })
      setEventToDelete(null)
    },
  })

  const events = data?.results || data || []
  const count = data?.count || events.length

  const handleOpenEdit = (id) => {
    setEditingEventId(id)
    setFormModalOpen(true)
  }

  const handleOpenCreate = () => {
    setEditingEventId(null)
    setFormModalOpen(true)
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Events & Calendar</h1>
          <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
            Explore institutional events, school holidays, or manage class schedules.
          </p>
        </div>

        {activeSection === 'MANAGE_EVENTS' && (
          <div className="flex items-center gap-3">
            {/* Table vs Calendar Toggle */}
            <div className="inline-flex rounded-lg border border-border p-0.5 bg-muted text-xs font-semibold">
              <button
                onClick={() => setViewTab('TABLE')}
                className={`px-3 py-1.5 rounded-md transition-all ${
                  viewTab === 'TABLE' ? 'bg-background text-primary shadow-xs' : 'text-muted-foreground'
                }`}
              >
                List View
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

            <button
              onClick={handleOpenCreate}
              className="px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold text-white bg-primary hover:bg-primary/90 shadow-xs transition-colors flex items-center gap-1.5 shrink-0"
            >
              <span>+</span> New Event
            </button>
          </div>
        )}
      </div>

      {/* Top Level Sections: 1. School Events & Calendar, 2. Manage Events */}
      <div className="flex border-b border-border space-x-6">
        <button
          type="button"
          onClick={() => setActiveSection('SCHOOL_EVENTS')}
          className={`pb-3 text-sm font-semibold border-b-2 transition cursor-pointer flex items-center gap-2 ${
            activeSection === 'SCHOOL_EVENTS'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          <span>📅</span>
          <span>1. School Events & Calendar</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveSection('MANAGE_EVENTS')}
          className={`pb-3 text-sm font-semibold border-b-2 transition cursor-pointer flex items-center gap-2 ${
            activeSection === 'MANAGE_EVENTS'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          <span>⚙️</span>
          <span>2. Manage & Schedule Events</span>
        </button>
      </div>

      {activeSection === 'SCHOOL_EVENTS' ? (
        <PortalEventsPage isEmbedded={true} />
      ) : (
        <>
          {viewTab === 'CALENDAR' ? (
            <CalendarView onOpenEditModal={handleOpenEdit} />
          ) : (
        <>
          {/* Filters Bar */}
          <div className="bg-background rounded-xl border border-border p-4 shadow-xs flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
            {/* Status Tabs */}
            <div className="flex items-center gap-1 overflow-x-auto pb-1 md:pb-0">
              {[
                { label: 'All', value: '' },
                { label: 'Published', value: 'PUBLISHED' },
                { label: 'Draft', value: 'DRAFT' },
                { label: 'Cancelled', value: 'CANCELLED' },
              ].map((tab) => (
                <button
                  key={tab.value}
                  onClick={() => {
                    setStatusFilter(tab.value)
                    setPage(1)
                  }}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-all ${
                    statusFilter === tab.value
                      ? 'bg-primary/10 text-primary font-semibold border border-primary/30'
                      : 'text-muted-foreground hover:bg-muted/50'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {/* Category Filter & Search */}
            <div className="flex items-center gap-2">
              <AppSelect
                value={categoryFilter}
                onChange={(e) => {
                  setCategoryFilter(e.target.value)
                  setPage(1)
                }}
                className="text-xs p-2 rounded-lg border border-border bg-background text-foreground outline-none"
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
                placeholder="Search title or content..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value)
                  setPage(1)
                }}
                className="text-xs p-2 rounded-lg border border-border w-48 sm:w-60 outline-none"
              />
            </div>
          </div>

          {/* Table */}
          <div className="bg-background rounded-xl border border-border shadow-sm overflow-hidden">
            {isLoading ? (
              <div className="p-16 text-center text-muted-foreground">
                <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2" />
                <p className="text-xs">Loading events...</p>
              </div>
            ) : isError ? (
              <div className="p-12 text-center text-rose-600 text-sm">
                Failed to load events.
                <button onClick={() => refetch()} className="ml-2 underline font-semibold">
                  Retry
                </button>
              </div>
            ) : events.length === 0 ? (
              <div className="p-16 text-center text-muted-foreground">
                <p className="text-base font-semibold text-foreground">No events found.</p>
                <p className="text-xs text-muted-foreground mt-1">Try adjusting filters or create a new event.</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-muted-foreground">
                  <thead className="bg-muted/50 border-b border-border text-[11px] font-bold uppercase tracking-wider text-muted-foreground">
                    <tr>
                      <th className="py-3 px-4">Event</th>
                      <th className="py-3 px-4">Category</th>
                      <th className="py-3 px-4">Date & Time</th>
                      <th className="py-3 px-4">Audience</th>
                      <th className="py-3 px-4">Status</th>
                      <th className="py-3 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {events.map((evt) => {
                      const categoryStyle = CATEGORY_COLORS[evt.category] || CATEGORY_COLORS.OTHER
                      const isCancelled = evt.status === 'CANCELLED'

                      return (
                        <tr key={evt.id} className="hover:bg-muted/50 transition-colors">
                          <td className="py-3 px-4">
                            <div className="flex items-center gap-2">
                              <span className={`font-semibold text-sm ${isCancelled ? 'line-through text-muted-foreground' : 'text-foreground'}`}>
                                {evt.title}
                              </span>
                              {evt.is_edited && (
                                <span className="px-1.5 py-0.5 rounded text-[10px] bg-muted text-muted-foreground border border-border">
                                  Edited
                                </span>
                              )}
                              {evt.attachment_count > 0 && (
                                <span className="text-[11px] text-muted-foreground" title={`${evt.attachment_count} attachments`}>
                                  📎 {evt.attachment_count}
                                </span>
                              )}
                            </div>
                            {evt.location && (
                              <div className="text-[11px] text-muted-foreground mt-0.5">
                                📍 {evt.location}
                              </div>
                            )}
                          </td>

                          <td className="py-3 px-4">
                            <span className={`px-2 py-0.5 rounded text-[11px] font-medium border ${categoryStyle.badge}`}>
                              {evt.category}
                            </span>
                          </td>

                          <td className="py-3 px-4">
                            <div className="font-medium text-foreground">
                              {new Date(evt.start_at).toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' })}
                            </div>
                            <div className="text-[11px] text-muted-foreground font-mono">
                              {evt.is_all_day ? 'All Day' : new Date(evt.start_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </div>
                          </td>

                          <td className="py-3 px-4">
                            <div className="flex items-center gap-1 flex-wrap">
                              {evt.audience_roles?.map((r) => (
                                <span key={r} className="px-1.5 py-0.5 rounded text-[10px] bg-muted text-muted-foreground">
                                  {r}
                                </span>
                              ))}
                            </div>
                          </td>

                          <td className="py-3 px-4">
                            {isCancelled ? (
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-700 border border-rose-200">
                                CANCELLED
                              </span>
                            ) : evt.status === 'DRAFT' ? (
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 border border-amber-200">
                                DRAFT
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-primary/15 text-primary border border-primary/30">
                                PUBLISHED
                              </span>
                            )}
                          </td>

                          <td className="py-3 px-4 text-right">
                            <div className="flex items-center justify-end gap-2">
                              <button
                                onClick={() => setDetailEventId(evt.id)}
                                className="px-2.5 py-1 text-xs font-semibold text-muted-foreground hover:text-primary hover:bg-muted rounded transition-colors"
                              >
                                View
                              </button>

                              <button
                                onClick={() => handleOpenEdit(evt.id)}
                                className="px-2.5 py-1 text-xs font-semibold text-primary hover:text-primary hover:bg-primary/10 rounded transition-colors"
                              >
                                Edit
                              </button>

                              {!isCancelled && (
                                <button
                                  onClick={() => setEventToCancel(evt)}
                                  className="px-2.5 py-1 text-xs font-semibold text-rose-600 hover:text-rose-800 hover:bg-rose-50 rounded transition-colors"
                                >
                                  Cancel
                                </button>
                              )}

                              <button
                                onClick={() => setEventToDelete(evt)}
                                className="px-2.5 py-1 text-xs font-semibold text-muted-foreground hover:text-rose-600 hover:bg-muted rounded transition-colors"
                              >
                                Delete
                              </button>
                            </div>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
        </>
      )}

      {/* Form Modal */}
      {formModalOpen && (
        <EventFormModal
          eventId={editingEventId}
          onClose={() => {
            setFormModalOpen(false)
            setEditingEventId(null)
          }}
          onSuccess={() => {
            setFormModalOpen(false)
            setEditingEventId(null)
          }}
        />
      )}

      {/* Detail Modal */}
      {detailEventId && (
        <EventDetailModal
          eventId={detailEventId}
          isManagement={true}
          onClose={() => setDetailEventId(null)}
          onEdit={(id) => handleOpenEdit(id)}
          onCancelClick={(evt) => setEventToCancel(evt)}
          onDeleteClick={(evt) => setEventToDelete(evt)}
        />
      )}

      {/* Cancel Modal */}
      {eventToCancel && (
        <CancelEventModal
          event={eventToCancel}
          onClose={() => setEventToCancel(null)}
          isPending={cancelMutation.isPending}
          onConfirm={(id, reason) => cancelMutation.mutate({ id, reason })}
        />
      )}

      {/* Delete Modal */}
      {eventToDelete && (
        <DeleteEventModal
          event={eventToDelete}
          onClose={() => setEventToDelete(null)}
          isPending={deleteMutation.isPending}
          onConfirm={(id) => deleteMutation.mutate(id)}
        />
      )}
    </div>
  )
}
