import api from '../../../services/api'

export const timetablesApi = {
  // Period Structures
  getPeriodStructures: (params) => api.get('/timetables/period-structures/', { params }),
  createPeriodStructure: (data) => api.post('/timetables/period-structures/', data),
  updatePeriodStructure: (id, data) => api.patch(`/timetables/period-structures/${id}/`, data),
  deletePeriodStructure: (id) => api.delete(`/timetables/period-structures/${id}/`),

  // Periods
  getPeriods: (params) => api.get('/timetables/periods/', { params }),
  createPeriod: (data) => api.post('/timetables/periods/', data),
  updatePeriod: (id, data) => api.patch(`/timetables/periods/${id}/`, data),
  deletePeriod: (id) => api.delete(`/timetables/periods/${id}/`),

  // Rooms
  getRooms: (params) => api.get('/timetables/rooms/', { params }),
  createRoom: (data) => api.post('/timetables/rooms/', data),
  updateRoom: (id, data) => api.patch(`/timetables/rooms/${id}/`, data),
  deleteRoom: (id) => api.delete(`/timetables/rooms/${id}/`),

  // Section Schedule & Bulk Save
  getSectionSchedule: (sectionId, periodStructureId = null) => {
    const params = { section_id: sectionId }
    if (periodStructureId) params.period_structure_id = periodStructureId
    return api.get('/timetables/section-schedule/', { params })
  },
  bulkSaveTimetable: (payload) => api.post('/timetables/bulk-save/', payload),

  // Copy Timetable
  previewCopyTimetable: (payload) => api.post('/timetables/copy-preview/', payload),
  confirmCopyTimetable: (payload) => api.post('/timetables/copy-confirm/', payload),

  // Personal Schedules
  getMySchedule: (params) => api.get('/timetables/my-schedule/', { params }),

  // Parent Schedules
  getParentChildren: () => api.get('/timetables/parent/children/'),
  getChildSchedule: (studentId) => api.get('/timetables/parent/child-schedule/', { params: { student_id: studentId } }),

  // Academic Helpers
  getAcademicYears: async () => {
    const response = await api.get('/academics/academic-years/')
    return response.data.results || response.data
  },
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
}
