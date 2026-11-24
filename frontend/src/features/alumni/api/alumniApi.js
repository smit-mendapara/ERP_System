import { api } from '../../../services/api'

export const alumniApi = {
  // Batches
  getBatches: async (params = {}) => {
    const res = await api.get('/alumni/batches/', { params })
    return res.data.results || res.data
  },

  getBatch: async (id) => {
    const res = await api.get(`/alumni/batches/${id}/`)
    return res.data
  },

  createBatch: async (data) => {
    const res = await api.post('/alumni/batches/', data)
    return res.data
  },

  updateBatch: async (id, data) => {
    const res = await api.patch(`/alumni/batches/${id}/`, data)
    return res.data
  },

  deleteBatch: async (id) => {
    const res = await api.delete(`/alumni/batches/${id}/`)
    return res.data
  },

  // Alumni Register
  getAlumniList: async (params = {}) => {
    const res = await api.get('/alumni/', { params })
    return res.data.results || res.data
  },

  getAlumniDetail: async (id) => {
    const res = await api.get(`/alumni/${id}/`)
    return res.data
  },

  updateAlumniProfile: async (id, data) => {
    const res = await api.patch(`/alumni/${id}/`, data)
    return res.data
  },

  unpromoteAlumni: async (id) => {
    const res = await api.delete(`/alumni/${id}/`)
    return res.data
  },

  // Promotions
  promoteStudent: async (data) => {
    const res = await api.post('/alumni/promote/', data)
    return res.data
  },

  bulkPromoteStudents: async (data) => {
    const res = await api.post('/alumni/bulk-promote/', data)
    return res.data
  },

  getEligibleStudents: async (params = {}) => {
    const res = await api.get('/alumni/eligible-students/', { params })
    return res.data.results || res.data
  },

  // Reports & Analytics
  getReports: async () => {
    const res = await api.get('/alumni/reports/')
    return res.data
  },

  exportCsvUrl: () => '/api/v1/alumni/export-csv/',

  // Portal Self-Service
  getPortalStatus: async () => {
    const res = await api.get('/alumni/portal/status/')
    return res.data
  },

  getPortalMe: async () => {
    const res = await api.get('/alumni/portal/me/')
    return res.data
  },

  updatePortalMe: async (data) => {
    const res = await api.patch('/alumni/portal/me/', data)
    return res.data
  },

  getPortalBatchmates: async (params = {}) => {
    const res = await api.get('/alumni/portal/batchmates/', { params })
    return res.data.results || res.data
  },
}
