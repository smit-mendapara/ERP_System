import api from '../../../services/api'

export const attendanceApi = {
  getMySections: async () => {
    const response = await api.get('/attendance/my-sections/')
    return response.data
  },

  // Student Attendance
  getStudentSheet: async ({ academic_year, section, date }) => {
    const params = { academic_year, section, date }
    const response = await api.get('/attendance/students/sheet/', { params })
    return response.data
  },

  saveStudentBulk: async (payload) => {
    const response = await api.post('/attendance/students/bulk/', payload)
    return response.data
  },

  correctStudent: async (id, payload) => {
    const response = await api.post(`/attendance/students/${id}/correct/`, payload)
    return response.data
  },

  getStudentSummary: async ({ academic_year, date, class_id, section_id }) => {
    const params = {
      academic_year,
      date,
      class: class_id || undefined,
      section: section_id || undefined,
    }
    const response = await api.get('/attendance/students/summary/', { params })
    return response.data
  },

  getStudentReport: async ({ academic_year, class_id, section_id, student_id, start_date, end_date }) => {
    const params = {
      academic_year: academic_year || undefined,
      class: class_id || undefined,
      section: section_id || undefined,
      student: student_id || undefined,
      start_date: start_date || undefined,
      end_date: end_date || undefined,
    }
    const response = await api.get('/attendance/students/report/', { params })
    return response.data
  },

  exportStudentCsv: async ({ academic_year, class_id, section_id, student_id, start_date, end_date }) => {
    const params = {
      academic_year: academic_year || undefined,
      class: class_id || undefined,
      section: section_id || undefined,
      student: student_id || undefined,
      start_date: start_date || undefined,
      end_date: end_date || undefined,
    }
    const response = await api.get('/attendance/students/export-csv/', {
      params,
      responseType: 'blob',
    })
    return response.data
  },

  // Staff Attendance
  getStaffSheet: async ({ date, department }) => {
    const params = { date, department: department || undefined }
    const response = await api.get('/attendance/staff/sheet/', { params })
    return response.data
  },

  saveStaffBulk: async (payload) => {
    const response = await api.post('/attendance/staff/bulk/', payload)
    return response.data
  },

  correctStaff: async (id, payload) => {
    const response = await api.post(`/attendance/staff/${id}/correct/`, payload)
    return response.data
  },

  getStaffSummary: async ({ date, department }) => {
    const params = { date, department: department || undefined }
    const response = await api.get('/attendance/staff/summary/', { params })
    return response.data
  },

  getStaffReport: async ({ staff_id, department_id, start_date, end_date }) => {
    const params = {
      staff: staff_id || undefined,
      department: department_id || undefined,
      start_date: start_date || undefined,
      end_date: end_date || undefined,
    }
    const response = await api.get('/attendance/staff/report/', { params })
    return response.data
  },

  exportStaffCsv: async ({ staff_id, department_id, start_date, end_date }) => {
    const params = {
      staff: staff_id || undefined,
      department: department_id || undefined,
      start_date: start_date || undefined,
      end_date: end_date || undefined,
    }
    const response = await api.get('/attendance/staff/export-csv/', {
      params,
      responseType: 'blob',
    })
    return response.data
  },
}

export default attendanceApi

