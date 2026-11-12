import api from '../../../services/api'

export const authApi = {
  getCsrfToken: async () => {
    const response = await api.get('/auth/csrf/')
    return response.data
  },

  login: async (credentials) => {
    const response = await api.post('/auth/login/', credentials)
    return response.data
  },

  getMe: async () => {
    const response = await api.get('/auth/me/')
    return response.data
  },

  logout: async () => {
    const response = await api.post('/auth/logout/')
    return response.data
  },

  changePassword: async (passwords) => {
    const response = await api.post('/auth/password-change/', passwords)
    return response.data
  },
}

export default authApi

