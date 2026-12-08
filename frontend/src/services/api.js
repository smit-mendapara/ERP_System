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

let inMemoryCsrfToken = null

function getCookieCsrfToken() {
  return document.cookie
    .split('; ')
    .find((row) => row.startsWith('csrftoken='))
    ?.split('=')[1]
}

// Request Interceptor
api.interceptors.request.use(
  async (config) => {
    const method = config.method?.toLowerCase() || ''
    const isSafeMethod = ['get', 'head', 'options', 'trace'].includes(method)

    if (!isSafeMethod) {
      let csrfToken = inMemoryCsrfToken || getCookieCsrfToken()
      if (!csrfToken && !config._csrfFetched && !config.url?.includes('/auth/csrf/')) {
        config._csrfFetched = true
        try {
          const res = await api.get('/auth/csrf/')
          csrfToken = res.data?.csrfToken || inMemoryCsrfToken || getCookieCsrfToken()
        } catch {
          // Proceed without token; server will enforce CSRF
        }
      }
      if (csrfToken) {
        config.headers['X-CSRFToken'] = csrfToken
      }
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response Interceptor for centralized error handling
api.interceptors.response.use(
  (response) => {
    if (response.data?.csrfToken) {
      inMemoryCsrfToken = response.data.csrfToken
    }
    return response
  },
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

