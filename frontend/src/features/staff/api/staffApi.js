import api from '../../../services/api'

export const staffApi = {
  // Staff Directory
  getStaffMembers: async (params = {}) => {
    const response = await api.get('/staff/members/', { params })
    return response.data
  },

  getStaffMember: async (id) => {
    const response = await api.get(`/staff/members/${id}/`)
    return response.data
  },

  createStaffMember: async (formData) => {
    const response = await api.post('/staff/members/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  updateStaffMember: async (id, formData) => {
    const response = await api.patch(`/staff/members/${id}/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  deactivateStaffMember: async (id) => {
    const response = await api.post(`/staff/members/${id}/deactivate/`)
    return response.data
  },

  activateStaffMember: async (id) => {
    const response = await api.post(`/staff/members/${id}/activate/`)
    return response.data
  },

  generateInvitation: async (id) => {
    const response = await api.post(`/staff/members/${id}/generate-invitation/`)
    return response.data
  },

  revokeInvitation: async (id) => {
    const response = await api.post(`/staff/members/${id}/revoke-invitation/`)
    return response.data
  },

  // Public Invitation Endpoints
  validateInvitationToken: async (token) => {
    const response = await api.get('/staff/invitations/validate/', { params: { token } })
    return response.data
  },

  acceptInvitation: async (data) => {
    const response = await api.post('/staff/invitations/accept/', data)
    return response.data
  },

  // Staff Categories
  getCategories: async (params = {}) => {
    const response = await api.get('/staff/categories/', { params })
    return response.data.results || response.data
  },

  createCategory: async (data) => {
    const response = await api.post('/staff/categories/', data)
    return response.data
  },

  updateCategory: async (id, data) => {
    const response = await api.patch(`/staff/categories/${id}/`, data)
    return response.data
  },

  deleteCategory: async (id) => {
    const response = await api.delete(`/staff/categories/${id}/`)
    return response.data
  },

  // Departments
  getDepartments: async (params = {}) => {
    const response = await api.get('/staff/departments/', { params })
    return response.data.results || response.data
  },

  createDepartment: async (data) => {
    const response = await api.post('/staff/departments/', data)
    return response.data
  },

  updateDepartment: async (id, data) => {
    const response = await api.patch(`/staff/departments/${id}/`, data)
    return response.data
  },

  deleteDepartment: async (id) => {
    const response = await api.delete(`/staff/departments/${id}/`)
    return response.data
  },

  // Designations
  getDesignations: async (params = {}) => {
    const response = await api.get('/staff/designations/', { params })
    return response.data.results || response.data
  },

  createDesignation: async (data) => {
    const response = await api.post('/staff/designations/', data)
    return response.data
  },

  updateDesignation: async (id, data) => {
    const response = await api.patch(`/staff/designations/${id}/`, data)
    return response.data
  },

  deleteDesignation: async (id) => {
    const response = await api.delete(`/staff/designations/${id}/`)
    return response.data
  },

  // Class Teacher Assignments
  getClassTeachers: async (params = {}) => {
    const response = await api.get('/staff/class-teachers/', { params })
    return response.data.results || response.data
  },

  assignClassTeacher: async (data) => {
    const response = await api.post('/staff/class-teachers/', data)
    return response.data
  },

  deleteClassTeacher: async (id) => {
    const response = await api.delete(`/staff/class-teachers/${id}/`)
    return response.data
  },

  // Subject Teacher Assignments
  getSubjectTeachers: async (params = {}) => {
    const response = await api.get('/staff/subject-teachers/', { params })
    return response.data.results || response.data
  },

  assignSubjectTeacher: async (data) => {
    const response = await api.post('/staff/subject-teachers/', data)
    return response.data
  },

  deleteSubjectTeacher: async (id) => {
    const response = await api.delete(`/staff/subject-teachers/${id}/`)
    return response.data
  },

  // Employee ID Configuration
  getEmployeeIDConfig: async () => {
    const response = await api.get('/school/employee-id-config/')
    return response.data
  },

  updateEmployeeIDConfig: async (data) => {
    const response = await api.put('/school/employee-id-config/', data)
    return response.data
  },
}

export default staffApi

