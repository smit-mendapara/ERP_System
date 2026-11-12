import api from '../../../services/api'

export const leavesApi = {
  // Leave Types
  getLeaveTypes: async (params = {}) => {
    const response = await api.get('/leaves/types/', { params })
    return response.data.results || response.data
  },

  createLeaveType: async (data) => {
    const response = await api.post('/leaves/types/', data)
    return response.data
  },

  updateLeaveType: async (id, data) => {
    const response = await api.patch(`/leaves/types/${id}/`, data)
    return response.data
  },

  toggleLeaveTypeActive: async (id) => {
    const response = await api.post(`/leaves/types/${id}/toggle-active/`)
    return response.data
  },

  deleteLeaveType: async (id) => {
    const response = await api.delete(`/leaves/types/${id}/`)
    return response.data
  },

  // Allocations
  getAllocations: async (params = {}) => {
    const response = await api.get('/leaves/allocations/', { params })
    return response.data.results || response.data
  },

  createAllocation: async (data) => {
    const response = await api.post('/leaves/allocations/', data)
    return response.data
  },

  updateAllocation: async (id, data) => {
    const response = await api.patch(`/leaves/allocations/${id}/`, data)
    return response.data
  },

  bulkAllocate: async (data) => {
    const response = await api.post('/leaves/allocations/bulk-allocate/', data)
    return response.data
  },

  // Days Calculation & Balances
  calculateDays: async (data) => {
    const response = await api.post('/leaves/calculate-days/', data)
    return response.data
  },

  getBalances: async (params = {}) => {
    const response = await api.get('/leaves/balances/', { params })
    return response.data
  },

  getDashboardMetrics: async (params = {}) => {
    const response = await api.get('/leaves/dashboard-metrics/', { params })
    return response.data
  },

  // Applications
  getApplications: async (params = {}) => {
    const response = await api.get('/leaves/applications/', { params })
    return response.data.results || response.data
  },

  getApplication: async (id) => {
    const response = await api.get(`/leaves/applications/${id}/`)
    return response.data
  },

  applyLeave: async (formData) => {
    const response = await api.post('/leaves/applications/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  },

  approveApplication: async (id, data = {}) => {
    const response = await api.post(`/leaves/applications/${id}/approve/`, data)
    return response.data
  },

  rejectApplication: async (id, data = {}) => {
    const response = await api.post(`/leaves/applications/${id}/reject/`, data)
    return response.data
  },

  requestCancellation: async (id, data) => {
    const response = await api.post(`/leaves/applications/${id}/request-cancellation/`, data)
    return response.data
  },

  decideCancellation: async (id, data) => {
    const response = await api.post(`/leaves/applications/${id}/decide-cancellation/`, data)
    return response.data
  },

  getAttendanceConflicts: async (id) => {
    const response = await api.get(`/leaves/applications/${id}/attendance-conflicts/`)
    return response.data
  },

  getDocumentDownloadUrl: (id) => {
    return `/api/v1/leaves/applications/${id}/document/`
  },

  getExportCsvUrl: (params = {}) => {
    const query = new URLSearchParams(params).toString()
    return `/api/v1/leaves/export-csv/?${query}`
  },
}

export default leavesApi

