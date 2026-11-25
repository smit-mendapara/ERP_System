import { api } from '../../../services/api'

const unwrap = (res) => res.data?.results ?? res.data

export const reportsApi = {
  getIndex: () => api.get('/reports/').then((r) => r.data),
  getReport: (slug, params = {}) => api.get(`/reports/${slug}/`, { params }).then((r) => r.data),
  exportReport: async (slug, params = {}, format = 'csv') => {
    const res = await api.get(`/reports/${slug}/export/`, {
      params: { ...params, format },
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${slug}.${format}`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },

  // Filter helpers
  getAcademicYears: () => api.get('/academics/academic-years/').then(unwrap),
  getAcademicClasses: (params = {}) => api.get('/academics/academic-classes/', { params }).then(unwrap),
  getExams: (params = {}) => api.get('/exams/', { params: { page_size: 100, ...params } }).then(unwrap),
  getStudents: (params = {}) => api.get('/students/', { params: { page_size: 100, ...params } }).then(unwrap),
  getGuardians: (params = {}) => api.get('/guardians/', { params: { page_size: 100, ...params } }).then(unwrap),
}

export default reportsApi
