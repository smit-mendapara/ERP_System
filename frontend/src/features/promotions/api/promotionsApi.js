import api from '../../../services/api'

export const promotionsApi = {
  // Academic Years for Promotion Setup
  getAcademicYears: async () => {
    const response = await api.get('/academics/academic-years/')
    return response.data.results || response.data
  },

  createDestinationAcademicYear: async (data) => {
    const response = await api.post('/promotions/academic-years/', data)
    return response.data
  },

  // Academic Classes and Sections for Target Year
  getAcademicClasses: async (yearId) => {
    const params = yearId ? { academic_year: yearId } : {}
    const response = await api.get('/academics/academic-classes/', { params })
    return response.data.results || response.data
  },

  getSections: async (academicClassId) => {
    const params = academicClassId ? { academic_class: academicClassId } : {}
    const response = await api.get('/academics/sections/', { params })
    return response.data.results || response.data
  },

  // Transitions
  getTransitions: async (params = {}) => {
    const response = await api.get('/promotions/transitions/', { params })
    return response.data.results || response.data
  },

  getTransition: async (id) => {
    const response = await api.get(`/promotions/transitions/${id}/`)
    return response.data
  },

  createTransition: async (data) => {
    const response = await api.post('/promotions/transitions/', data)
    return response.data
  },

  getTransitionProgress: async (transitionId) => {
    const response = await api.get(`/promotions/transitions/${transitionId}/progress/`)
    return response.data
  },

  getDecisions: async (transitionId, params = {}) => {
    const response = await api.get(`/promotions/transitions/${transitionId}/decisions/`, { params })
    return response.data
  },

  saveDecisions: async (transitionId, decisions, meta = {}) => {
    const payload = {
      decisions,
      ...meta,
    }
    const response = await api.post(`/promotions/transitions/${transitionId}/save-decisions/`, payload)
    return response.data
  },

  previewClassPromotion: async (transitionId, academicClassId) => {
    const response = await api.post(`/promotions/transitions/${transitionId}/preview-class/`, {
      academic_class_id: academicClassId,
    })
    return response.data
  },

  confirmClassPromotion: async (transitionId, academicClassId) => {
    const response = await api.post(`/promotions/transitions/${transitionId}/confirm-class/`, {
      academic_class_id: academicClassId,
    })
    return response.data
  },

  graduateClass: async (data, transitionId = null) => {
    if (transitionId) {
      const response = await api.post(`/promotions/transitions/${transitionId}/graduate-class/`, data)
      return response.data
    }
    const response = await api.post('/promotions/graduate-class/', data)
    return response.data
  },

  previewWholeSchoolPromotion: async (transitionId) => {
    const response = await api.post(`/promotions/transitions/${transitionId}/preview-whole-school/`)
    return response.data
  },

  confirmWholeSchoolPromotion: async (transitionId) => {
    const response = await api.post(`/promotions/transitions/${transitionId}/confirm-whole-school/`)
    return response.data
  },

  // Post-Promotion Decision Changes
  changeFinalizedDecision: async (decisionId, data) => {
    const response = await api.post(`/promotions/decisions/${decisionId}/change/`, data)
    return response.data
  },

  // Roll-Number Reshuffle
  previewRollNumberReshuffle: async (data) => {
    const response = await api.post('/promotions/roll-numbers/preview/', data)
    return response.data
  },

  confirmRollNumberReshuffle: async (data) => {
    const response = await api.post('/promotions/roll-numbers/confirm/', data)
    return response.data
  },

  // History & Audit Trail
  getPromotionHistory: async (params = {}) => {
    const response = await api.get('/promotions/history/', { params })
    return response.data
  },

  getStudentPromotionHistory: async (studentId) => {
    const response = await api.get(`/promotions/students/${studentId}/history/`)
    return response.data
  },

  exportPromotionHistoryCsv: async (params = {}) => {
    const response = await api.get('/promotions/history/', {
      params: { ...params, export: 'csv' },
      responseType: 'blob',
    })
    return response.data
  },
}
