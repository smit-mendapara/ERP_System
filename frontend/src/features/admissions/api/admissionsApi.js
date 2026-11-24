import api from '../../../services/api'

export const admissionsApi = {
  // Dashboard & Reports
  getDashboard: async (params = {}) => {
    const response = await api.get('/admissions/dashboard/', { params })
    return response.data
  },

  getReports: async (params = {}) => {
    const response = await api.get('/admissions/reports/', { params })
    return response.data
  },

  // Enquiries
  getEnquiries: async (params = {}) => {
    const response = await api.get('/admissions/enquiries/', { params })
    return response.data
  },

  getEnquiryById: async (id) => {
    const response = await api.get(`/admissions/enquiries/${id}/`)
    return response.data
  },

  createEnquiry: async (data) => {
    const response = await api.post('/admissions/enquiries/', data)
    return response.data
  },

  updateEnquiry: async (id, data) => {
    const response = await api.patch(`/admissions/enquiries/${id}/`, data)
    return response.data
  },

  deleteEnquiry: async (id) => {
    const response = await api.delete(`/admissions/enquiries/${id}/`)
    return response.data
  },

  convertToApplication: async (id) => {
    const response = await api.post(`/admissions/enquiries/${id}/convert/`)
    return response.data
  },

  exportEnquiriesCsv: async (params = {}) => {
    const response = await api.get('/admissions/enquiries/export/', {
      params,
      responseType: 'blob',
    })
    const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8;' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `admission_enquiries_${new Date().toISOString().slice(0, 10)}.csv`)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    return true
  },

  // Applications
  getApplications: async (params = {}) => {
    const response = await api.get('/admissions/applications/', { params })
    return response.data
  },

  getApplicationById: async (id) => {
    const response = await api.get(`/admissions/applications/${id}/`)
    return response.data
  },

  createApplication: async (data) => {
    const response = await api.post('/admissions/applications/', data)
    return response.data
  },

  updateApplication: async (id, data) => {
    const response = await api.patch(`/admissions/applications/${id}/`, data)
    return response.data
  },

  deleteApplication: async (id) => {
    const response = await api.delete(`/admissions/applications/${id}/`)
    return response.data
  },

  submitApplication: async (id) => {
    const response = await api.post(`/admissions/applications/${id}/submit/`)
    return response.data
  },

  reviewApplication: async (id, data) => {
    const response = await api.post(`/admissions/applications/${id}/review/`, data)
    return response.data
  },

  decideApplication: async (id, data) => {
    const response = await api.post(`/admissions/applications/${id}/decision/`, data)
    return response.data
  },

  confirmAdmission: async (id, data) => {
    const response = await api.post(`/admissions/applications/${id}/confirm/`, data)
    return response.data
  },

  exportApplicationsCsv: async (params = {}) => {
    const response = await api.get('/admissions/applications/export/', {
      params,
      responseType: 'blob',
    })
    const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8;' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `admission_applications_${new Date().toISOString().slice(0, 10)}.csv`)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    return true
  },

  // Documents
  uploadDocument: async (applicationId, formData) => {
    const response = await api.post(`/admissions/applications/${applicationId}/documents/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  verifyDocument: async (documentId, data) => {
    const response = await api.post(`/admissions/documents/${documentId}/verify/`, data)
    return response.data
  },

  // Assessments
  scheduleAssessment: async (applicationId, data) => {
    const response = await api.post(`/admissions/applications/${applicationId}/assessments/`, data)
    return response.data
  },

  updateAssessment: async (assessmentId, data) => {
    const response = await api.patch(`/admissions/assessments/${assessmentId}/`, data)
    return response.data
  },

  deleteAssessment: async (assessmentId) => {
    const response = await api.delete(`/admissions/assessments/${assessmentId}/`)
    return response.data
  },

  // Class Capacity
  getClassCapacities: async (params = {}) => {
    const response = await api.get('/admissions/capacity/', { params })
    return response.data
  },

  setClassCapacity: async (data) => {
    const response = await api.post('/admissions/capacity/', data)
    return response.data
  },

  // Student Invitations
  getStudentInvitation: async (studentId) => {
    const response = await api.get(`/admissions/invitations/student/${studentId}/`)
    return response.data
  },

  generateStudentInvitation: async (studentId, action = 'generate') => {
    const response = await api.post(`/admissions/invitations/student/${studentId}/`, { action })
    return response.data
  },

  // Public Invitation endpoints
  validateStudentInviteToken: async (token) => {
    const response = await api.get(`/admissions/invitations/validate/${token}/`)
    return response.data
  },

  acceptStudentInvite: async (data) => {
    const response = await api.post('/admissions/invitations/accept/', data)
    return response.data
  },

  // Public Admission Portals (Enquiry & Application)
  getPublicOptions: async () => {
    const response = await api.get('/admissions/public/options/')
    return response.data
  },

  submitPublicEnquiry: async (data) => {
    const response = await api.post('/admissions/public/enquiries/', data)
    return response.data
  },

  submitPublicApplication: async (formData) => {
    const response = await api.post('/admissions/public/applications/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },
}

export default admissionsApi
