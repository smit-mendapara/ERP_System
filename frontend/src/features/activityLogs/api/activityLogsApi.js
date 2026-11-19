import api from '../../../services/api'

export const activityLogsApi = {
  /**
   * Fetch paginated list of activity logs with optional filters.
   */
  getActivityLogs: async (params = {}) => {
    const response = await api.get('/activity-logs/', { params })
    return response.data
  },

  /**
   * Fetch detailed view of a single activity log entry.
   */
  getActivityLogById: async (id) => {
    const response = await api.get(`/activity-logs/${id}/`)
    return response.data
  },

  /**
   * Export activity logs as CSV file using the current active filters.
   */
  exportActivityLogsCsv: async (params = {}) => {
    const response = await api.get('/activity-logs/export/', {
      params,
      responseType: 'blob',
    })

    // Create a download link for the CSV blob
    const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8;' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    
    // Extract filename from response header or generate default
    const contentDisposition = response.headers['content-disposition']
    let fileName = `activity_logs_${new Date().toISOString().slice(0, 10)}.csv`
    if (contentDisposition) {
      const match = contentDisposition.match(/filename="?([^"]+)"?/)
      if (match && match[1]) {
        fileName = match[1]
      }
    }
    
    link.setAttribute('download', fileName)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    
    return true
  },
}
