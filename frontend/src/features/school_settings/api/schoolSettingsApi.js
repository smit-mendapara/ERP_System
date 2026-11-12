import api from '../../../services/api'

export const schoolSettingsApi = {
  getProfile: async () => {
    const response = await api.get('/school/profile/')
    return response.data
  },

  updateProfile: async (data) => {
    // Determine whether sending FormData or JSON
    const headers = data instanceof FormData ? { 'Content-Type': 'multipart/form-data' } : {}
    const response = await api.put('/school/profile/', data, { headers })
    return response.data
  },

  getWorkingDays: async () => {
    const response = await api.get('/school/working-days/')
    return response.data
  },

  updateWorkingDays: async (days) => {
    const response = await api.post('/school/working-days/', { days })
    return response.data
  },

  // Admission Number Config
  getAdmissionNumberConfig: async () => {
    const response = await api.get('/school/admission-number-config/')
    return response.data
  },

  updateAdmissionNumberConfig: async (data) => {
    const response = await api.put('/school/admission-number-config/', data)
    return response.data
  },

  // Roll Number Config
  getRollNumberConfig: async () => {
    const response = await api.get('/school/roll-number-config/')
    return response.data
  },

  updateRollNumberConfig: async (data) => {
    const response = await api.put('/school/roll-number-config/', data)
    return response.data
  },

  // Certificate Templates
  getCertificateTemplates: async (params = {}) => {
    const response = await api.get('/school/certificate-templates/', { params })
    if (Array.isArray(response.data)) return response.data
    if (Array.isArray(response.data?.results)) return response.data.results
    return []
  },

  getCertificatePlaceholders: async () => {
    const response = await api.get('/school/certificate-templates/placeholders/')
    return response.data
  },

  createCertificateTemplate: async (data) => {
    const response = await api.post('/school/certificate-templates/', data)
    return response.data
  },

  updateCertificateTemplate: async (id, data) => {
    const response = await api.put(`/school/certificate-templates/${id}/`, data)
    return response.data
  },

  activateCertificateTemplate: async (id) => {
    const response = await api.post(`/school/certificate-templates/${id}/activate/`)
    return response.data
  },

  previewCertificateTemplate: async (id, sampleData = {}) => {
    const response = await api.post(`/school/certificate-templates/${id}/preview/`, { sample_data: sampleData })
    return response.data
  },
}

export default schoolSettingsApi


