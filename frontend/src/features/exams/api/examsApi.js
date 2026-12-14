import { api as apiClient } from '../../../services/api'

const unwrap = (res) => res.data?.results ?? res.data

const downloadBlob = async (url, filename) => {
  const res = await apiClient.get(url, { responseType: 'blob' })
  const blobUrl = window.URL.createObjectURL(new Blob([res.data]))
  const link = document.createElement('a')
  link.href = blobUrl
  link.setAttribute('download', filename)
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(blobUrl)
}

export const examsApi = {
  // Academic helpers
  getAcademicYears: () => apiClient.get('/academics/academic-years/').then(unwrap),
  getAcademicClasses: (params = {}) => apiClient.get('/academics/academic-classes/', { params }).then(unwrap),
  getSubjects: (params = {}) => apiClient.get('/academics/subjects/', { params }).then(unwrap),
  getStudents: (params = {}) => apiClient.get('/students/', { params }).then(unwrap),

  // Exam Types
  getExamTypes: () => apiClient.get('/exam-types/', { params: { page_size: 100 } }).then(unwrap),
  getExamTypesPage: (params = {}) => apiClient.get('/exam-types/', { params }).then((r) => r.data),
  createExamType: (data) => apiClient.post('/exam-types/', data).then((r) => r.data),
  updateExamType: (id, data) => apiClient.patch(`/exam-types/${id}/`, data).then((r) => r.data),
  deleteExamType: (id) => apiClient.delete(`/exam-types/${id}/`).then((r) => r.data),

  // Exams
  getExams: (params = {}) => apiClient.get('/exams/', { params: { page_size: 100, ...params } }).then(unwrap),
  getExamsPage: (params = {}) => apiClient.get('/exams/', { params }).then((r) => r.data),
  createExam: (data) => apiClient.post('/exams/', data).then((r) => r.data),
  updateExam: (id, data) => apiClient.patch(`/exams/${id}/`, data).then((r) => r.data),
  cancelExam: (id, reason) => apiClient.post(`/exams/${id}/cancel/`, { reason }).then((r) => r.data),
  applyToClasses: (id, data) => apiClient.post(`/exams/${id}/apply-to-classes/`, data).then((r) => r.data),

  // Schedules
  getSchedules: (examId, params = {}) => apiClient.get(`/exams/${examId}/schedules/`, { params }).then(unwrap),
  getSchedulesPage: (examId, params = {}) => apiClient.get(`/exams/${examId}/schedules/`, { params }).then((r) => r.data),
  createSchedule: (examId, data) => apiClient.post(`/exams/${examId}/schedules/`, data).then((r) => r.data),
  updateSchedule: (examId, id, data) => apiClient.patch(`/exams/${examId}/schedules/${id}/`, data).then((r) => r.data),
  deleteSchedule: (examId, id) => apiClient.delete(`/exams/${examId}/schedules/${id}/`).then((r) => r.data),

  // Grade Schemes
  getGradeSchemes: (params = {}) => apiClient.get('/grade-schemes/', { params }).then(unwrap),
  getGradeSchemesPage: (params = {}) => apiClient.get('/grade-schemes/', { params }).then((r) => r.data),
  createGradeScheme: (data) => apiClient.post('/grade-schemes/', data).then((r) => r.data),
  updateGradeScheme: (id, data) => apiClient.patch(`/grade-schemes/${id}/`, data).then((r) => r.data),
  activateGradeScheme: (id) => apiClient.post(`/grade-schemes/${id}/activate/`).then((r) => r.data),

  // Publication
  getPublicationStatus: (examId, classId) =>
    apiClient.get(`/exams/${examId}/classes/${classId}/publication-status/`).then((r) => r.data),
  publishClass: (examId, classId) =>
    apiClient.post(`/exams/${examId}/classes/${classId}/publish/`).then((r) => r.data),
  unpublishClass: (examId, classId, reason) =>
    apiClient.post(`/exams/${examId}/classes/${classId}/unpublish/`, { reason }).then((r) => r.data),
  markDoneOnBehalf: (examId, sectionId, reason) =>
    apiClient.post(`/exams/${examId}/sections/${sectionId}/mark-done-on-behalf/`, { reason }).then((r) => r.data),
  revertDoneOnBehalf: (examId, sectionId, reason) =>
    apiClient.post(`/exams/${examId}/sections/${sectionId}/revert-done-on-behalf/`, { reason }).then((r) => r.data),

  // Marks (Admin & Matrix)
  getMarksMatrix: (examId, classId, params = {}) =>
    apiClient.get(`/exams/${examId}/classes/${classId}/marks-matrix/`, { params }).then((r) => r.data),
  saveMarksMatrix: (examId, classId, entries) =>
    apiClient.post(`/exams/${examId}/classes/${classId}/marks-matrix/`, { entries }).then((r) => r.data),
  getMarksGrid: (examId, classId, subjectId) =>
    apiClient.get(`/exams/${examId}/classes/${classId}/subjects/${subjectId}/marks-grid/`).then((r) => r.data),
  saveMarks: (examId, classId, subjectId, rows) =>
    apiClient.post(`/exams/${examId}/classes/${classId}/subjects/${subjectId}/marks/`, { rows }).then((r) => r.data),
  importMarksCsv: (examId, classId, subjectId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return apiClient.post(`/exams/${examId}/classes/${classId}/subjects/${subjectId}/marks/import/`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then((r) => r.data)
  },
  correctMark: (examId, markId, data) =>
    apiClient.post(`/exams/${examId}/marks/${markId}/correct/`, data).then((r) => r.data),

  // Report Card Preview
  previewReportCard: (examId, classId, studentId) =>
    apiClient.get(`/exams/${examId}/classes/${classId}/students/${studentId}/report-card/`).then((r) => r.data),
  downloadAdminReportCardPdf: (examId, classId, studentId, admNo) =>
    downloadBlob(`/exams/${examId}/classes/${classId}/students/${studentId}/report-card/?format=pdf`, `report-card-${admNo || studentId}.pdf`),

  // Reports
  getReport: (reportType, params = {}) =>
    apiClient.get(`/reports/${reportType}/`, { params }).then((r) => r.data),
  getStudentHistory: (studentId, params = {}) =>
    apiClient.get(`/reports/student-report-card-history/${studentId}/`, { params }).then((r) => r.data),
  exportReportCsv: (reportType, params = {}) => {
    const qs = new URLSearchParams({ ...params, export: 'csv' }).toString()
    return downloadBlob(`/reports/${reportType}/?${qs}`, `exam-${reportType}.csv`)
  },
  exportReportPdf: (reportType, params = {}) => {
    const qs = new URLSearchParams({ ...params, export: 'pdf' }).toString()
    return downloadBlob(`/reports/${reportType}/?${qs}`, `exam-${reportType}.pdf`)
  },

  // Teacher Portal
  getTeacherExams: () => apiClient.get('/teacher/exams/').then((r) => r.data),
  getTeacherMarksGrid: (examId, classId, subjectId) =>
    apiClient.get(`/teacher/exams/${examId}/classes/${classId}/subjects/${subjectId}/marks-grid/`).then((r) => r.data),
  saveTeacherMarks: (examId, classId, subjectId, rows) =>
    apiClient.post(`/teacher/exams/${examId}/classes/${classId}/subjects/${subjectId}/marks/`, { rows }).then((r) => r.data),
  importTeacherMarksCsv: (examId, classId, subjectId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return apiClient.post(`/teacher/exams/${examId}/classes/${classId}/subjects/${subjectId}/marks/import/`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then((r) => r.data)
  },
  markSectionDone: (examId, sectionId) =>
    apiClient.post(`/teacher/exams/${examId}/sections/${sectionId}/mark-done/`).then((r) => r.data),
  revertSectionDone: (examId, sectionId) =>
    apiClient.post(`/teacher/exams/${examId}/sections/${sectionId}/revert-done/`).then((r) => r.data),
  getTeacherClassResults: (examId, classId, params = {}) =>
    apiClient.get(`/teacher/exams/${examId}/classes/${classId}/results/`, { params }).then((r) => r.data),

  // Parent / Student Portal
  getPortalResults: (params = {}) => apiClient.get('/portal/results/', { params }).then((r) => r.data),
  getPortalResultDetail: (reportCardId) => apiClient.get(`/portal/results/${reportCardId}/`).then((r) => r.data),
  downloadPortalResultPdf: (reportCardId, filename = 'report-card.pdf') =>
    downloadBlob(`/portal/results/${reportCardId}/download/`, filename),
}

export default examsApi
