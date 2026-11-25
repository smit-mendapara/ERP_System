import { api } from '../../../services/api'

export const eventsApi = {
  // Management endpoints (Admin, Principal, Teacher)
  getEvents: async (params = {}) => {
    const res = await api.get('/events/', { params })
    return res.data
  },

  getEvent: async (id) => {
    const res = await api.get(`/events/${id}/`)
    return res.data
  },

  createEvent: async (data) => {
    const res = await api.post('/events/', data)
    return res.data
  },

  updateEvent: async (id, data) => {
    const res = await api.patch(`/events/${id}/`, data)
    return res.data
  },

  cancelEvent: async (id, cancel_reason) => {
    const res = await api.post(`/events/${id}/cancel/`, { cancel_reason })
    return res.data
  },

  deleteEvent: async (id) => {
    const res = await api.delete(`/events/${id}/`)
    return res.data
  },

  uploadAttachment: async (eventId, file, order = 0) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('order', order)
    const res = await api.post(`/events/${eventId}/attachments/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return res.data
  },

  removeAttachment: async (eventId, attachmentId) => {
    const res = await api.delete(`/events/${eventId}/attachments/${attachmentId}/`)
    return res.data
  },

  // Calendar aggregator endpoint (All authenticated users)
  getCalendarItems: async ({ from, to }) => {
    const res = await api.get('/calendar/', { params: { from, to } })
    return res.data
  },

  // Portal feed endpoints (Student, Parent, Teacher, Staff, Alumni)
  getPortalEvents: async (params = {}) => {
    const res = await api.get('/portal/events/', { params })
    return res.data
  },

  getPortalEvent: async (id) => {
    const res = await api.get(`/portal/events/${id}/`)
    return res.data
  },

  getAcademicClasses: async () => {
    const res = await api.get('/academics/classes/')
    return res.data?.results || res.data || []
  },
}
