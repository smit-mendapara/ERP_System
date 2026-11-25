import { api } from '../../../services/api'

export const dashboardApi = {
  getDashboard: () => api.get('/dashboard/').then((r) => r.data),
}

export default dashboardApi
