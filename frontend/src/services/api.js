import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
  withCredentials: true, // For HTTP-only session cookies and CSRF
})

// Request Interceptor
api.interceptors.request.use(
  (config) => {
    // Read CSRF token from cookie if present
    const csrfToken = document.cookie
      .split('; ')
      .find((row) => row.startsWith('csrftoken='))
      ?.split('=')[1]

    if (csrfToken && !['get', 'head', 'options', 'trace'].includes(config.method?.toLowerCase() || '')) {
      config.headers['X-CSRFToken'] = csrfToken
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response Interceptor for centralized error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response ? error.response.status : null

    if (status === 401) {
      // Unauthorized: could redirect to login when auth is implemented
      console.warn('Unauthorized request. Session may have expired.')
    } else if (status === 403) {
      console.warn('Access forbidden: insufficient permissions.')
    } else if (status === 500) {
      console.error('Internal server error encountered.')
    }

    return Promise.reject(error)
  }
)

export default api

