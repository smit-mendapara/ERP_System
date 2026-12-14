import api from '../../../services/api'

export const studentsApi = {
  // Student List with filtering & search
  getStudents: async (params = {}) => {
    const response = await api.get('/students/', { params })
    return response.data
  },

  // Student Detail
  getStudent: async (id) => {
    const response = await api.get(`/students/${id}/`)
    return response.data
  },

  // Create Student (with optional initial enrolment)
  createStudent: async (data) => {
    const response = await api.post('/students/', data)
    return response.data
  },

  // Update Student Profile
  updateStudent: async (id, data) => {
    const response = await api.patch(`/students/${id}/`, data)
    return response.data
  },

  // Delete Student
  deleteStudent: async (id) => {
    const response = await api.delete(`/students/${id}/`)
    return response.data
  },

  // Change Student Status (ACTIVE, INACTIVE, GRADUATED)
  changeStudentStatus: async (id, newStatus) => {
    const response = await api.post(`/students/${id}/change-status/`, { status: newStatus })
    return response.data
  },

  // Upload Student Photo
  uploadStudentPhoto: async (id, formData) => {
    const response = await api.post(`/students/${id}/upload-photo/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  // Student Enrolments
  getStudentEnrolments: async (studentId) => {
    const response = await api.get(`/students/${studentId}/enrolments/`)
    return response.data.results || response.data
  },

  createStudentEnrolment: async (studentId, data) => {
    const response = await api.post(`/students/${studentId}/enrolments/`, data)
    return response.data
  },

  // Student Documents
  getStudentDocuments: async (studentId) => {
    const response = await api.get(`/students/${studentId}/documents/`)
    return response.data.results || response.data
  },

  uploadStudentDocument: async (studentId, formData) => {
    const response = await api.post(`/students/${studentId}/documents/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  deleteStudentDocument: async (studentId, documentId) => {
    const response = await api.delete(`/students/${studentId}/documents/${documentId}/`)
    return response.data
  },

  downloadStudentDocument: async (studentId, documentId) => {
    const response = await api.get(`/students/${studentId}/documents/${documentId}/download/`, {
      responseType: 'blob',
    })
    return response.data
  },

  // Roll Number Bulk Assignment
  getRollNumbersStatus: async (params) => {
    const response = await api.get('/students/roll-numbers/status/', { params })
    return response.data
  },

  assignRollNumbers: async (data) => {
    const response = await api.post('/students/roll-numbers/assign/', data)
    return response.data
  },

  // Certificate Generation & Preview
  previewStudentCertificate: async (studentId, data) => {
    const response = await api.post(`/students/${studentId}/certificates/preview/`, data)
    return response.data
  },

  generateStudentCertificate: async (studentId, data) => {
    const response = await api.post(`/students/${studentId}/certificates/generate/`, data)
    return response.data
  },

  // Student Portal Invitations
  getStudentInvitation: async (studentId) => {
    const response = await api.get(`/admissions/invitations/student/${studentId}/`)
    return response.data
  },

  manageStudentInvitation: async (studentId, action = 'generate') => {
    const response = await api.post(`/admissions/invitations/student/${studentId}/`, { action })
    return response.data
  },
}

export default studentsApi

