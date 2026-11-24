import { api } from '../../../services/api'

export const noticesApi = {
  // Management endpoints (Admin, Principal, Teacher)
  getNotices: async (params = {}) => {
    const res = await api.get('/notices/', { params })
    return res.data
  },

  getNotice: async (id) => {
    const res = await api.get(`/notices/${id}/`)
    return res.data
  },

  createNotice: async (data) => {
    const res = await api.post('/notices/', data)
    return res.data
  },

  updateNotice: async (id, data) => {
    const res = await api.patch(`/notices/${id}/`, data)
    return res.data
  },

  deleteNotice: async (id) => {
    const res = await api.delete(`/notices/${id}/`)
    return res.data
  },

  uploadAttachment: async (noticeId, file, order = 0) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('order', order)
    const res = await api.post(`/notices/${noticeId}/attachments/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return res.data
  },

  removeAttachment: async (noticeId, attachmentId) => {
    const res = await api.delete(`/notices/${noticeId}/attachments/${attachmentId}/`)
    return res.data
  },

  getAssignedClasses: async () => {
    const res = await api.get('/notices/assigned-classes/')
    return res.data
  },

  // Read-only Portal feed endpoints (Student, Parent, Teacher, Staff, Alumni)
  getPortalNotices: async (params = {}) => {
    const res = await api.get('/portal/notices/', { params })
    return res.data
  },

  getPortalNotice: async (id) => {
    const res = await api.get(`/portal/notices/${id}/`)
    return res.data
  },
}
