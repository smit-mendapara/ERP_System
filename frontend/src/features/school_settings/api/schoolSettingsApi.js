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
}

export default schoolSettingsApi


