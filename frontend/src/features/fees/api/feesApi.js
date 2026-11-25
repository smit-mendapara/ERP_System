import { api } from '../../../services/api'

export const feesApi = {
  // Fee Heads
  getFeeHeads: async () => {
    const res = await api.get('/fee-heads/')
    return res.data?.results || res.data || []
  },
  createFeeHead: async (data) => (await api.post('/fee-heads/', data)).data,
  updateFeeHead: async (id, data) => (await api.patch(`/fee-heads/${id}/`, data)).data,
  deleteFeeHead: async (id) => (await api.delete(`/fee-heads/${id}/`)).data,

  // Fee Structures
  getFeeStructures: async (params = {}) => {
    const res = await api.get('/fee-structures/', { params })
    return res.data?.results || res.data || []
  },
  createFeeStructure: async (data) => (await api.post('/fee-structures/', data)).data,
  updateFeeStructure: async (id, data) => (await api.patch(`/fee-structures/${id}/`, data)).data,
  deleteFeeStructure: async (id) => (await api.delete(`/fee-structures/${id}/`)).data,
  activateFeeStructure: async (id) => (await api.post(`/fee-structures/${id}/activate/`)).data,

  // Overrides
  getOverrides: async (params = {}) => {
    const res = await api.get('/student-fee-overrides/', { params })
    return res.data?.results || res.data || []
  },
  createOverride: async (data) => (await api.post('/student-fee-overrides/', data)).data,

  // Ledger Generation & Class Summary
  getLedgerClassSummary: async (academicYearId) =>
    (await api.get('/ledger/class-summary/', { params: { academic_year_id: academicYearId || undefined } })).data,
  generateLedger: async (data) => (await api.post('/ledger/generate/', data)).data,
  generateSchoolLedger: async (academicYearId) =>
    (await api.post('/ledger/generate-school/', { academic_year_id: academicYearId })).data,

  // Invoices
  getInvoices: async (params = {}) => {
    const res = await api.get('/invoices/', { params })
    return res.data
  },
  getInvoice: async (id) => (await api.get(`/invoices/${id}/`)).data,
  cancelInvoice: async (id, reason) => (await api.post(`/invoices/${id}/cancel/`, { reason })).data,
  addLateFee: async (id, data) => (await api.post(`/invoices/${id}/late-fee/`, data)).data,
  applyConcession: async (id, data) => (await api.post(`/invoices/${id}/concessions/`, data)).data,
  applyWaiver: async (id, data) => (await api.post(`/invoices/${id}/waivers/`, data)).data,
  recordManualPayment: async (id, formData) =>
    (await api.post(`/invoices/${id}/payments/manual/`, formData)).data,

  // Payments, Attempts & Receipts
  getPayments: async (params = {}) => (await api.get('/payments/', { params })).data,
  getPaymentAttempts: async (params = {}) => (await api.get('/payment-attempts/', { params })).data,
  getReceipts: async (params = {}) => (await api.get('/receipts/', { params })).data,
  downloadReceiptPdf: async (receiptId, receiptNumber) => {
    const res = await api.get(`/receipts/${receiptId}/pdf/`, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
    const a = document.createElement('a')
    a.href = url
    a.setAttribute('download', `${receiptNumber || 'receipt'}.pdf`)
    document.body.appendChild(a)
    a.click()
    a.remove()
    window.URL.revokeObjectURL(url)
  },

  // Reports
  getReport: async (type, params = {}) => (await api.get(`/reports/${type}/`, { params })).data,
  downloadReportCsv: async (type, params = {}) => {
    const res = await api.get(`/reports/${type}/`, {
      params: { ...params, export: 'csv' },
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }))
    const a = document.createElement('a')
    a.href = url
    a.setAttribute('download', `fee-${type}-report.csv`)
    document.body.appendChild(a)
    a.click()
    a.remove()
    window.URL.revokeObjectURL(url)
  },

  // Parent-only Portal
  getPortalFees: async (params = {}) => {
    const res = await api.get('/portal/fees/', { params })
    return res.data?.results || res.data || []
  },
  getPortalFeeDetail: async (id) => (await api.get(`/portal/fees/${id}/`)).data,
  payOnline: async (invoiceId) => (await api.post(`/portal/fees/${invoiceId}/pay-online/`, {})).data,
  confirmOnline: async (invoiceId, data) =>
    (await api.post(`/portal/fees/${invoiceId}/confirm-online/`, data)).data,
  mockGatewayCallback: async (data) => (await api.post('/mock-gateway/callback/', data)).data,
}

export default feesApi
