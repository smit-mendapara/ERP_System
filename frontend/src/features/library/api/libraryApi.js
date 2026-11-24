import { api } from '../../../services/api'

export const libraryApi = {
  // Books & Catalogue
  getBooks: async (params = {}) => {
    const response = await api.get('/library/books/', { params })
    return response.data.results || response.data
  },

  getBook: async (id) => {
    const response = await api.get(`/library/books/${id}/`)
    return response.data
  },

  createBook: async (data) => {
    let payload = data
    let headers = {}
    if (data.cover_image instanceof File) {
      const formData = new FormData()
      Object.keys(data).forEach((key) => {
        if (key === 'author_ids') {
          data.author_ids.forEach((id) => formData.append('author_ids', id))
        } else if (data[key] !== null && data[key] !== undefined) {
          formData.append(key, data[key])
        }
      })
      payload = formData
      headers = { 'Content-Type': 'multipart/form-data' }
    }
    const response = await api.post('/library/books/', payload, { headers })
    return response.data
  },

  updateBook: async (id, data) => {
    let payload = data
    let headers = {}
    if (data.cover_image instanceof File) {
      const formData = new FormData()
      Object.keys(data).forEach((key) => {
        if (key === 'author_ids') {
          data.author_ids.forEach((aId) => formData.append('author_ids', aId))
        } else if (data[key] !== null && data[key] !== undefined) {
          formData.append(key, data[key])
        }
      })
      payload = formData
      headers = { 'Content-Type': 'multipart/form-data' }
    }
    const response = await api.patch(`/library/books/${id}/`, payload, { headers })
    return response.data
  },

  archiveBook: async (id) => {
    const response = await api.post(`/library/books/${id}/archive/`)
    return response.data
  },

  // Physical Copies
  getCopies: async (params = {}) => {
    const response = await api.get('/library/copies/', { params })
    return response.data.results || response.data
  },

  getCopy: async (id) => {
    const response = await api.get(`/library/copies/${id}/`)
    return response.data
  },

  createCopy: async (data) => {
    const response = await api.post('/library/copies/', data)
    return response.data
  },

  updateCopy: async (id, data) => {
    const response = await api.patch(`/library/copies/${id}/`, data)
    return response.data
  },

  archiveCopy: async (id) => {
    const response = await api.post(`/library/copies/${id}/archive/`)
    return response.data
  },

  lookupCopy: async (params) => {
    const response = await api.get('/library/copies/lookup/', { params })
    return response.data
  },

  // Masters: Authors, Publishers, Categories
  getAuthors: async (params = {}) => {
    const response = await api.get('/library/authors/', { params })
    return response.data.results || response.data
  },

  createAuthor: async (data) => {
    const response = await api.post('/library/authors/', data)
    return response.data
  },

  updateAuthor: async (id, data) => {
    const response = await api.patch(`/library/authors/${id}/`, data)
    return response.data
  },

  getPublishers: async (params = {}) => {
    const response = await api.get('/library/publishers/', { params })
    return response.data.results || response.data
  },

  createPublisher: async (data) => {
    const response = await api.post('/library/publishers/', data)
    return response.data
  },

  updatePublisher: async (id, data) => {
    const response = await api.patch(`/library/publishers/${id}/`, data)
    return response.data
  },

  getCategories: async (params = {}) => {
    const response = await api.get('/library/categories/', { params })
    return response.data.results || response.data
  },

  createCategory: async (data) => {
    const response = await api.post('/library/categories/', data)
    return response.data
  },

  updateCategory: async (id, data) => {
    const response = await api.patch(`/library/categories/${id}/`, data)
    return response.data
  },

  // Acquisitions
  getAcquisitions: async (params = {}) => {
    const response = await api.get('/library/acquisitions/', { params })
    return response.data.results || response.data
  },

  createAcquisition: async (data) => {
    const response = await api.post('/library/acquisitions/', data)
    return response.data
  },

  // Circulation (Issue, Return, Renew, Loans)
  lookupBorrower: async (params) => {
    const response = await api.get('/library/borrower-lookup/', { params })
    return response.data
  },

  issueBook: async (data) => {
    const response = await api.post('/library/circulation/issue/', data)
    return response.data
  },

  returnBook: async (data) => {
    const response = await api.post('/library/circulation/return/', data)
    return response.data
  },

  renewLoan: async (data) => {
    const response = await api.post('/library/circulation/renew/', data)
    return response.data
  },

  getLoans: async (params = {}) => {
    const response = await api.get('/library/loans/', { params })
    return response.data.results || response.data
  },

  getLoan: async (id) => {
    const response = await api.get(`/library/loans/${id}/`)
    return response.data
  },

  // Reservations
  getReservations: async (params = {}) => {
    const response = await api.get('/library/reservations/', { params })
    return response.data.results || response.data
  },

  createReservation: async (data) => {
    const response = await api.post('/library/reservations/', data)
    return response.data
  },

  cancelReservation: async (id) => {
    const response = await api.post(`/library/reservations/${id}/cancel/`)
    return response.data
  },

  // Fines & Payments
  getFines: async (params = {}) => {
    const response = await api.get('/library/fines/', { params })
    return response.data.results || response.data
  },

  payFine: async (data) => {
    const response = await api.post('/library/fines/pay/', data)
    return response.data
  },

  waiveFine: async (data) => {
    const response = await api.post('/library/fines/waive/', data)
    return response.data
  },

  // Lost & Damaged Incidents
  getIncidents: async (params = {}) => {
    const response = await api.get('/library/incidents/', { params })
    return response.data.results || response.data
  },

  reportIncident: async (data) => {
    const response = await api.post('/library/incidents/report/', data)
    return response.data
  },

  resolveIncident: async (data) => {
    const response = await api.post('/library/incidents/resolve/', data)
    return response.data
  },

  // Stock Verification
  getStockVerifications: async (params = {}) => {
    const response = await api.get('/library/stock-verification/', { params })
    return response.data.results || response.data
  },

  getStockVerification: async (id) => {
    const response = await api.get(`/library/stock-verification/${id}/`)
    return response.data
  },

  startStockVerification: async (data) => {
    const response = await api.post('/library/stock-verification/', data)
    return response.data
  },

  scanStockBarcode: async (verificationId, data) => {
    const response = await api.post(`/library/stock-verification/${verificationId}/scan/`, data)
    return response.data
  },

  finalizeStockVerification: async (verificationId) => {
    const response = await api.post(`/library/stock-verification/${verificationId}/finalize/`)
    return response.data
  },

  // Configuration & Settings
  getRules: async () => {
    const response = await api.get('/library/rules/')
    return response.data
  },

  updateRule: async (borrowerType, data) => {
    const response = await api.put(`/library/rules/${borrowerType}/`, data)
    return response.data
  },

  getSettings: async () => {
    const response = await api.get('/library/settings/')
    return response.data
  },

  updateSettings: async (data) => {
    const response = await api.patch('/library/settings/', data)
    return response.data
  },

  getLibrarians: async (params = {}) => {
    const response = await api.get('/library/librarians/librarians/', { params })
    return response.data
  },

  designateLibrarian: async (userId) => {
    const response = await api.post('/library/librarians/designate/', { user_id: userId })
    return response.data
  },

  revokeLibrarian: async (userId) => {
    const response = await api.post('/library/librarians/revoke/', { user_id: userId })
    return response.data
  },

  // Dashboard & Reports
  getDashboardMetrics: async () => {
    const response = await api.get('/library/dashboard/')
    return response.data
  },

  getReportData: async (reportType, params = {}) => {
    const response = await api.get('/library/reports/', {
      params: { report_type: reportType, ...params },
    })
    return response.data
  },

  exportReportCsv: (reportType, params = {}) => {
    const query = new URLSearchParams({ report_type: reportType, export: 'true', ...params }).toString()
    window.open(`/api/v1/library/reports/?${query}`, '_blank')
  },

  // Borrower Self-Service
  getMyProfile: async () => {
    const response = await api.get('/library/self-service/my-profile/')
    return response.data
  },

  getMyLoans: async () => {
    const response = await api.get('/library/self-service/my-loans/')
    return response.data
  },

  getMyReservations: async () => {
    const response = await api.get('/library/self-service/my-reservations/')
    return response.data
  },

  getMyFines: async () => {
    const response = await api.get('/library/self-service/my-fines/')
    return response.data
  },

  selfRenewLoan: async (loanId) => {
    const response = await api.post('/library/self-service/renew-loan/', { loan_id: loanId })
    return response.data
  },

  selfReserveBook: async (bookId, notes = '') => {
    const response = await api.post('/library/self-service/reserve-book/', { book_id: bookId, notes })
    return response.data
  },

  selfCancelReservation: async (reservationId) => {
    const response = await api.post('/library/self-service/cancel-reservation/', {
      reservation_id: reservationId,
    })
    return response.data
  },

  getMyNotifications: async (params = {}) => {
    const response = await api.get('/library/self-service/my-notifications/', { params })
    return response.data
  },

  markNotificationRead: async (notificationId) => {
    const response = await api.post('/library/self-service/mark-notification-read/', {
      notification_id: notificationId,
    })
    return response.data
  },
}

export default libraryApi
