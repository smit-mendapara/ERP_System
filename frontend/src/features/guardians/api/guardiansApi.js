import api from '../../../services/api'

export const guardiansApi = {
  // Families Directory
  getFamilies: async (params = {}) => {
    const response = await api.get('/guardians/families/', { params })
    return response.data?.results || response.data || []
  },

  getFamily: async (id) => {
    const response = await api.get(`/guardians/families/${id}/`)
    return response.data
  },

  createFamily: async (data) => {
    const response = await api.post('/guardians/families/', data)
    return response.data
  },

  updateFamily: async (id, data) => {
    const response = await api.patch(`/guardians/families/${id}/`, data)
    return response.data
  },

  toggleFamilyStatus: async (id) => {
    const response = await api.post(`/guardians/families/${id}/toggle-status/`)
    return response.data
  },

  changePrimaryGuardian: async (familyId, guardianId) => {
    const response = await api.post(`/guardians/families/${familyId}/change-primary/`, { guardian_id: guardianId })
    return response.data
  },

  addGuardianToFamily: async (familyId, data) => {
    const response = await api.post(`/guardians/families/${familyId}/add-guardian/`, data)
    return response.data
  },

  removeGuardianFromFamily: async (familyId, guardianId) => {
    const response = await api.delete(`/guardians/families/${familyId}/guardians/${guardianId}/`)
    return response.data
  },

  // Search Families for Option B Sibling Admission
  searchFamiliesForAdmission: async (query = '') => {
    const response = await api.get('/guardians/families/search-admission/', { params: { q: query } })
    return response.data?.results || response.data || []
  },

  // Student-Guardian Relationships
  getStudentGuardians: async (studentId) => {
    const response = await api.get(`/students/${studentId}/guardians/`)
    return response.data?.results || response.data || []
  },

  updateRelationship: async (relationshipId, relationshipType) => {
    const response = await api.patch(`/guardians/relationships/${relationshipId}/`, {
      relationship_type: relationshipType,
    })
    return response.data
  },

  unlinkRelationship: async (relationshipId) => {
    const response = await api.delete(`/guardians/relationships/${relationshipId}/`)
    return response.data
  },

  updateGuardian: async (guardianId, data) => {
    const response = await api.patch(`/guardians/members/${guardianId}/`, data)
    return response.data
  },

  // Guardian Portal Invitations
  getGuardianInvitation: async (guardianId) => {
    const response = await api.get(`/guardians/invitations/guardian/${guardianId}/`)
    return response.data
  },

  manageGuardianInvitation: async (guardianId, action = 'generate') => {
    const response = await api.post(`/guardians/invitations/guardian/${guardianId}/`, { action })
    return response.data
  },

  validateGuardianInviteToken: async (token) => {
    const response = await api.get(`/guardians/invitations/validate/${token}/`)
    return response.data
  },

  acceptGuardianInvite: async (payload) => {
    const response = await api.post('/guardians/invitations/accept/', payload)
    return response.data
  },

  // Backward compatibility aliases
  getGuardians: async (params = {}) => {
    return guardiansApi.getFamilies(params)
  },

  getGuardian: async (id) => {
    return guardiansApi.getFamily(id)
  },

  toggleGuardianStatus: async (id) => {
    return guardiansApi.toggleFamilyStatus(id)
  },
}

export default guardiansApi
