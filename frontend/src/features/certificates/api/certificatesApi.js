import { api } from '../../../services/api'

export const certificatesApi = {
  // Types
  getCertificateTypes: async (params = {}) => {
    try {
      const res = await api.get('/certificates/types/', { params })
      return res.data.results || res.data
    } catch (err) {
      // Fallback to portal types endpoint if restricted or for students/parents
      const res = await api.get('/certificates/portal/types/')
      return res.data.results || res.data
    }
  },

  getCertificateType: async (id) => {
    const res = await api.get(`/certificates/types/${id}/`)
    return res.data
  },

  updateCertificateType: async (id, data) => {
    const res = await api.patch(`/certificates/types/${id}/`, data)
    return res.data
  },

  // Templates
  getTemplates: async (params = {}) => {
    const res = await api.get('/certificates/templates/', { params })
    return res.data.results || res.data
  },

  getTemplate: async (id) => {
    const res = await api.get(`/certificates/templates/${id}/`)
    return res.data
  },

  createTemplate: async (data) => {
    const res = await api.post('/certificates/templates/', data)
    return res.data
  },

  updateTemplate: async (id, data) => {
    const res = await api.patch(`/certificates/templates/${id}/`, data)
    return res.data
  },

  createTemplateVersion: async (templateId, data) => {
    const res = await api.post(`/certificates/templates/${templateId}/versions/`, data)
    return res.data
  },

  previewTemplate: async (data) => {
    const res = await api.post('/certificates/templates/preview/', data)
    return res.data
  },

  // Register & Issuance
  getCertificates: async (params = {}) => {
    const res = await api.get('/certificates/register/', { params })
    return res.data
  },

  getCertificate: async (id) => {
    try {
      const res = await api.get(`/certificates/register/${id}/`)
      return res.data
    } catch (err) {
      // Fallback for students and parents via portal endpoint
      const res = await api.get(`/certificates/portal/${id}/detail/`)
      return res.data
    }
  },

  issueCertificate: async (data) => {
    const res = await api.post('/certificates/register/issue/', data)
    return res.data
  },

  bulkIssueCertificates: async (data) => {
    const res = await api.post('/certificates/register/bulk-issue/', data)
    return res.data
  },

  cancelCertificate: async (id, reason) => {
    const res = await api.post(`/certificates/register/${id}/cancel/`, { reason })
    return res.data
  },

  reissueCertificate: async (id, customInputs = {}) => {
    const res = await api.post(`/certificates/register/${id}/reissue/`, { custom_inputs: customInputs })
    return res.data
  },

  downloadCertificatePdf: async (id, certNumber) => {
    const res = await api.get(`/certificates/register/${id}/pdf/`, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${(certNumber || 'certificate').replace(/\//g, '_')}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },

  // Requests Queue (Admin / Principal)
  getRequests: async (params = {}) => {
    const res = await api.get('/certificates/requests/', { params })
    return res.data
  },

  approveRequest: async (id) => {
    const res = await api.post(`/certificates/requests/${id}/approve/`)
    return res.data
  },

  rejectRequest: async (id, reason) => {
    const res = await api.post(`/certificates/requests/${id}/reject/`, { reason })
    return res.data
  },

  // Student & Parent Portal
  getMyStudents: async () => {
    const res = await api.get('/certificates/portal/my-students/')
    return res.data
  },

  getMyCertificates: async (params = {}) => {
    const res = await api.get('/certificates/portal/my-certificates/', { params })
    return res.data.results || res.data
  },

  getMyRequests: async (params = {}) => {
    const res = await api.get('/certificates/portal/my-requests/', { params })
    return res.data.results || res.data
  },

  submitRequest: async (data) => {
    const res = await api.post('/certificates/portal/request/', data)
    return res.data
  },

  withdrawRequest: async (id) => {
    const res = await api.post(`/certificates/portal/${id}/withdraw/`)
    return res.data
  },

  downloadPortalPdf: async (id, certNumber) => {
    const res = await api.get(`/certificates/portal/${id}/pdf/`, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${(certNumber || 'certificate').replace(/\//g, '_')}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },

  // Public Verification
  verifyCertificate: async (code) => {
    const res = await api.get(`/certificates/verify/${code}/`)
    return res.data
  },
}
