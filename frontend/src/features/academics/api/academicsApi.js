import api from '../../../services/api'

export const academicsApi = {
  // Academic Years
  getAcademicYears: async () => {
    const response = await api.get('/academics/academic-years/')
    return response.data.results || response.data
  },

  createAcademicYear: async (data) => {
    const response = await api.post('/academics/academic-years/', data)
    return response.data
  },

  activateAcademicYear: async (id) => {
    const response = await api.post(`/academics/academic-years/${id}/activate/`)
    return response.data
  },

  deleteAcademicYear: async (id) => {
    const response = await api.delete(`/academics/academic-years/${id}/`)
    return response.data
  },

  // Academic Terms
  getAcademicTerms: async (yearId) => {
    const params = yearId ? { academic_year: yearId } : {}
    const response = await api.get('/academics/academic-terms/', { params })
    return response.data.results || response.data
  },

  createAcademicTerm: async (data) => {
    const response = await api.post('/academics/academic-terms/', data)
    return response.data
  },

  deleteAcademicTerm: async (id) => {
    const response = await api.delete(`/academics/academic-terms/${id}/`)
    return response.data
  },

  // Class Grades (Reusable Definitions)
  getClassGrades: async (isActive = null) => {
    const params = isActive !== null ? { is_active: isActive } : {}
    const response = await api.get('/academics/class-grades/', { params })
    return response.data.results || response.data
  },

  createClassGrade: async (data) => {
    const response = await api.post('/academics/class-grades/', data)
    return response.data
  },

  updateClassGrade: async (id, data) => {
    const response = await api.patch(`/academics/class-grades/${id}/`, data)
    return response.data
  },

  deleteClassGrade: async (id) => {
    const response = await api.delete(`/academics/class-grades/${id}/`)
    return response.data
  },

  // Academic Classes (Offerings in an Academic Year)
  getAcademicClasses: async (yearId) => {
    const params = yearId ? { academic_year: yearId } : {}
    const response = await api.get('/academics/academic-classes/', { params })
    return response.data.results || response.data
  },

  createAcademicClass: async (data) => {
    const response = await api.post('/academics/academic-classes/', data)
    return response.data
  },

  deleteAcademicClass: async (id) => {
    const response = await api.delete(`/academics/academic-classes/${id}/`)
    return response.data
  },

  // Sections
  getSections: async (academicClassId) => {
    const params = academicClassId ? { academic_class: academicClassId } : {}
    const response = await api.get('/academics/sections/', { params })
    return response.data.results || response.data
  },

  createSection: async (data) => {
    const response = await api.post('/academics/sections/', data)
    return response.data
  },

  deleteSection: async (id) => {
    const response = await api.delete(`/academics/sections/${id}/`)
    return response.data
  },

  // Subjects (Global Catalogue)
  getSubjects: async (params = {}) => {
    const response = await api.get('/academics/subjects/', { params })
    return response.data.results || response.data
  },

  createSubject: async (data) => {
    const response = await api.post('/academics/subjects/', data)
    return response.data
  },

  updateSubject: async (id, data) => {
    const response = await api.patch(`/academics/subjects/${id}/`, data)
    return response.data
  },

  deleteSubject: async (id) => {
    const response = await api.delete(`/academics/subjects/${id}/`)
    return response.data
  },

  toggleSubjectActive: async (id) => {
    const response = await api.post(`/academics/subjects/${id}/toggle-active/`)
    return response.data
  },

  // Class Subject Allocations
  getClassSubjects: async (params = {}) => {
    const finalParams = typeof params === 'string' ? { academic_class: params } : (params || {})
    const response = await api.get('/academics/class-subjects/', { params: finalParams })
    return response.data.results || response.data
  },

  createClassSubject: async (data) => {
    const response = await api.post('/academics/class-subjects/', data)
    return response.data
  },

  updateClassSubject: async (id, data) => {
    const response = await api.patch(`/academics/class-subjects/${id}/`, data)
    return response.data
  },

  deleteClassSubject: async (id) => {
    const response = await api.delete(`/academics/class-subjects/${id}/`)
    return response.data
  },

  toggleClassSubjectActive: async (id) => {
    const response = await api.post(`/academics/class-subjects/${id}/toggle-active/`)
    return response.data
  },
}

export default academicsApi

