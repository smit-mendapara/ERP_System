import api from '../../../services/api'

export const holidaysApi = {
  // Categories
  getCategories: async (params = {}) => {
    const response = await api.get('/holidays/categories/', { params })
    return response.data.results || response.data
  },

  createCategory: async (data) => {
    const response = await api.post('/holidays/categories/', data)
    return response.data
  },

  updateCategory: async (id, data) => {
    const response = await api.patch(`/holidays/categories/${id}/`, data)
    return response.data
  },

  toggleCategoryActive: async (id) => {
    const response = await api.post(`/holidays/categories/${id}/toggle-active/`)
    return response.data
  },

  deleteCategory: async (id) => {
    const response = await api.delete(`/holidays/categories/${id}/`)
    return response.data
  },

  // Holidays
  getHolidays: async (params = {}) => {
    const response = await api.get('/holidays/', { params })
    return response.data.results || response.data
  },

  getHoliday: async (id) => {
    const response = await api.get(`/holidays/${id}/`)
    return response.data
  },

  createHoliday: async (data) => {
    const response = await api.post('/holidays/', data)
    return response.data
  },

  updateHoliday: async (id, data) => {
    const response = await api.patch(`/holidays/${id}/`, data)
    return response.data
  },

  toggleHolidayActive: async (id) => {
    const response = await api.post(`/holidays/${id}/toggle-active/`)
    return response.data
  },

  deleteHoliday: async (id) => {
    const response = await api.delete(`/holidays/${id}/`)
    return response.data
  },

  checkConflicts: async (data) => {
    const response = await api.post('/holidays/check-conflicts/', data)
    return response.data
  },

  getAttendanceConflicts: async (id) => {
    const response = await api.get(`/holidays/${id}/attendance-conflicts/`)
    return response.data
  },

  // Calendar
  getCalendarEvents: async (params) => {
    const response = await api.get('/holidays/calendar/', { params })
    return response.data
  },

  // Copy Holidays
  copyPreview: async (data) => {
    const response = await api.post('/holidays/copy-preview/', data)
    return response.data
  },

  copyConfirm: async (data) => {
    const response = await api.post('/holidays/copy-confirm/', data)
    return response.data
  },
}

export default holidaysApi

