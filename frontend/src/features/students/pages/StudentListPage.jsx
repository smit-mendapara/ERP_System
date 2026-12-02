import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import studentsApi from '../api/studentsApi'
import academicsApi from '../../academics/api/academicsApi'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import Alert from '@/components/ui/AppAlert'
import RollNumberAssignModal from '../components/RollNumberAssignModal'

import AppSelect from '@/components/ui/AppSelect'
export function StudentListPage() {
  const { roles } = useAuth()
  const isSchoolAdmin = roles.some((r) => ['School Admin', 'Admin'].includes(r))
  const isPrincipal = roles.includes('Principal')
  const canModify = isSchoolAdmin || isPrincipal
  const queryClient = useQueryClient()

  // Filter States
  const [search, setSearch] = useState('')
  const [selectedYearId, setSelectedYearId] = useState('')
  const [selectedClassId, setSelectedClassId] = useState('')
  const [selectedSectionId, setSelectedSectionId] = useState('')
  const [selectedStatus, setSelectedStatus] = useState('')
  const [page, setPage] = useState(1)
  const [feedback, setFeedback] = useState(null)
  const [isRollModalOpen, setIsRollModalOpen] = useState(false)


  // Fetch Academic Years for filtering
  const { data: years = [] } = useQuery({
    queryKey: ['academicYears'],
    queryFn: academicsApi.getAcademicYears,
  })

  // Fetch Academic Classes for selected year
  const { data: academicClasses = [] } = useQuery({
    queryKey: ['academicClasses', selectedYearId],
    queryFn: () => academicsApi.getAcademicClasses(selectedYearId),
    enabled: Boolean(selectedYearId),
  })

  // Fetch Sections for selected class
  const { data: sections = [] } = useQuery({
    queryKey: ['sections', selectedClassId],
    queryFn: () => academicsApi.getSections(selectedClassId),
    enabled: Boolean(selectedClassId),
  })

  // Fetch Students with search and filters
  const { data: studentResponse = {}, isLoading, isError } = useQuery({
    queryKey: ['students', search, selectedYearId, selectedClassId, selectedSectionId, selectedStatus, page],
    queryFn: () => {
      const params = { page }
      if (search.trim()) params.search = search.trim()
      if (selectedYearId) params.academic_year = selectedYearId
      if (selectedClassId) params.academic_class = selectedClassId
      if (selectedSectionId) params.section = selectedSectionId
      if (selectedStatus) params.status = selectedStatus
      return studentsApi.getStudents(params)
    },
  })

  const students = studentResponse.results || (Array.isArray(studentResponse) ? studentResponse : [])
  const totalCount = studentResponse.count || students.length
  const totalPages = Math.ceil(totalCount / 20) || 1

  const selectedYear = years.find((y) => y.id === selectedYearId)
  const selectedClass = academicClasses.find((c) => c.id === selectedClassId)
  const selectedSection = sections.find((s) => s.id === selectedSectionId)

  // Handle status toggle mutation
  const statusMutation = useMutation({
    mutationFn: ({ id, newStatus }) => studentsApi.changeStudentStatus(id, newStatus),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ['students'] })
      setFeedback({
        type: 'success',
        message: `Student '${updated.full_name}' is now ${updated.status_display}.`,
      })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to update student status.',
      })
    },
  })

  const resetFilters = () => {
    setSearch('')
    setSelectedYearId('')
    setSelectedClassId('')
    setSelectedSectionId('')
    setSelectedStatus('')
    setPage(1)
  }

  const getStatusBadge = (status) => {
    switch (status) {
      case 'ACTIVE':
        return <Badge variant="success">Active</Badge>
      case 'INACTIVE':
        return <Badge variant="neutral">Inactive</Badge>
      case 'GRADUATED':
        return <Badge variant="primary">Graduated</Badge>
      default:
        return <Badge variant="neutral">{status}</Badge>
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-3">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">Student Directory</h1>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-semibold bg-primary/10 text-primary border border-primary/30">
              {totalCount} Student{totalCount === 1 ? '' : 's'}
            </span>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Maintain permanent institutional student profiles, academic placements, and enrolment history.
          </p>
        </div>

        {canModify && (
          <div>
            <Link
              to="/students/new"
              className="inline-flex items-center justify-center px-4 py-2.5 text-sm font-semibold text-white bg-primary rounded-xl hover:bg-primary/90 shadow-xs transition"
            >
              + Register New Student
            </Link>
          </div>
        )}
      </div>

      {feedback && (
        <Alert variant={feedback.type} onClose={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {/* Filter Toolbar */}
      <div className="p-4 bg-background rounded-2xl border border-border shadow-xs space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {/* Search */}
          <div className="lg:col-span-2">
            <label className="block text-xs font-semibold text-muted-foreground mb-1">Search</label>
            <input
              type="text"
              placeholder="Search by admission no, name..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              className="w-full px-3 py-2 text-sm rounded-xl border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>

          {/* Academic Year */}
          <div>
            <label className="block text-xs font-semibold text-muted-foreground mb-1">Academic Year</label>
            <AppSelect
              value={selectedYearId}
              onChange={(e) => {
                setSelectedYearId(e.target.value)
                setSelectedClassId('')
                setSelectedSectionId('')
                setPage(1)
              }}
              className="w-full px-3 py-2 text-sm rounded-xl border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
            >
              <option value="">All Academic Years</option>
              {years.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '★' : ''}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Class */}
          <div>
            <label className="block text-xs font-semibold text-muted-foreground mb-1">Class</label>
            <AppSelect
              value={selectedClassId}
              disabled={!selectedYearId || academicClasses.length === 0}
              onChange={(e) => {
                setSelectedClassId(e.target.value)
                setSelectedSectionId('')
                setPage(1)
              }}
              className="w-full px-3 py-2 text-sm rounded-xl border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50"
            >
              <option value="">All Classes</option>
              {academicClasses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.class_grade_name}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Section */}
          <div>
            <label className="block text-xs font-semibold text-muted-foreground mb-1">Section</label>
            <AppSelect
              value={selectedSectionId}
              disabled={!selectedClassId || sections.length === 0}
              onChange={(e) => {
                setSelectedSectionId(e.target.value)
                setPage(1)
              }}
              className="w-full px-3 py-2 text-sm rounded-xl border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50"
            >
              <option value="">All Sections</option>
              {sections.map((s) => (
                <option key={s.id} value={s.id}>
                  Section {s.name}
                </option>
              ))}
            </AppSelect>
          </div>
        </div>

        {/* Second Row: Status Filter and Reset */}
        <div className="flex items-center justify-between pt-2 border-t border-border text-xs">
          <div className="flex items-center space-x-2">
            <span className="font-semibold text-muted-foreground">Status Filter:</span>
            <div className="inline-flex rounded-lg bg-muted p-0.5">
              {['', 'ACTIVE', 'INACTIVE', 'GRADUATED'].map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => {
                    setSelectedStatus(s)
                    setPage(1)
                  }}
                  className={`px-3 py-1 rounded-md font-medium transition cursor-pointer ${
                    selectedStatus === s
                      ? 'bg-background text-primary shadow-2xs font-semibold'
                      : 'text-muted-foreground hover:text-foreground'
                  }`}
                >
                  {s === '' ? 'All' : s.charAt(0) + s.slice(1).toLowerCase()}
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-3">
            {canModify && selectedYearId && selectedClassId && selectedSectionId && (
              <button
                type="button"
                onClick={() => setIsRollModalOpen(true)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-primary/10 border border-primary/30 text-primary hover:bg-primary/15 rounded-lg text-xs font-semibold cursor-pointer transition shadow-2xs"
              >
                <span>★ Assign Roll Numbers</span>
              </button>
            )}

            {(search || selectedYearId || selectedClassId || selectedSectionId || selectedStatus) && (
              <button
                type="button"
                onClick={resetFilters}
                className="text-xs font-semibold text-primary hover:text-primary cursor-pointer"
              >
                Clear All Filters
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Student Table */}
      <div className="bg-background rounded-2xl border border-border shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-16 text-center text-sm text-muted-foreground">
            <div className="h-8 w-8 border-3 border-primary/30 border-t-indigo-600 rounded-full animate-spin mx-auto mb-3"></div>
            Loading student records...
          </div>
        ) : isError ? (
          <div className="py-12 text-center text-sm text-destructive">
            Failed to retrieve student directory. Please check network connection.
          </div>
        ) : students.length === 0 ? (
          <div className="py-16 text-center">
            <div className="h-14 w-14 bg-primary/10 text-primary rounded-2xl mx-auto flex items-center justify-center font-bold text-xl mb-3">
              🎓
            </div>
            <p className="text-base font-bold text-foreground">No students found</p>
            <p className="text-sm text-muted-foreground mt-1 max-w-sm mx-auto">
              {search || selectedYearId || selectedClassId || selectedStatus
                ? 'No students match your filter criteria. Try adjusting or clearing your filters.'
                : 'Get started by registering your first student.'}
            </p>
            <div className="mt-5">
              <Link
                to="/students/new"
                className="inline-flex items-center px-4 py-2 text-sm font-semibold text-white bg-primary rounded-xl hover:bg-primary/90 transition"
              >
                + Register First Student
              </Link>
            </div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-muted/50 text-muted-foreground text-xs uppercase font-semibold">
                <tr>
                  <th className="px-5 py-3 text-left">Student</th>
                  <th className="px-4 py-3 text-left">Admission No</th>
                  <th className="px-4 py-3 text-left">Class & Section</th>
                  <th className="px-4 py-3 text-center">Roll No</th>
                  <th className="px-4 py-3 text-center">Gender</th>
                  <th className="px-4 py-3 text-center">Status</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-background">
                {students.map((student) => {
                  const enrolment = student.current_enrolment
                  const initial = student.first_name ? student.first_name.charAt(0).toUpperCase() : 'S'

                  return (
                    <tr key={student.id} className="hover:bg-muted/50 transition-colors">
                      {/* Name & Photo */}
                      <td className="px-5 py-3.5">
                        <div className="flex items-center space-x-3">
                          {student.photo ? (
                            <img
                              src={student.photo}
                              alt={student.full_name}
                              className="h-10 w-10 rounded-full object-cover border border-border shrink-0"
                            />
                          ) : (
                            <div className="h-10 w-10 rounded-full bg-primary/15 text-primary font-bold flex items-center justify-center text-sm shrink-0">
                              {initial}
                            </div>
                          )}
                          <div>
                            <Link
                              to={`/students/${student.id}`}
                              className="font-bold text-foreground hover:text-primary transition truncate max-w-xs block"
                            >
                              {student.full_name}
                            </Link>
                            <span className="text-xs text-muted-foreground block">DOB: {student.date_of_birth}</span>
                          </div>
                        </div>
                      </td>

                      {/* Admission No */}
                      <td className="px-4 py-3.5 font-mono text-xs font-semibold text-foreground">
                        {student.admission_number}
                      </td>

                      {/* Class & Section */}
                      <td className="px-4 py-3.5 text-foreground">
                        {enrolment ? (
                          <div>
                            <span className="font-semibold">{enrolment.academic_class_name}</span>
                            <span className="text-muted-foreground"> - Section {enrolment.section_name}</span>
                            <span className="text-[11px] text-muted-foreground block">{enrolment.academic_year_name}</span>
                          </div>
                        ) : (
                          <span className="text-xs text-muted-foreground italic">Not Enrolled</span>
                        )}
                      </td>

                      {/* Roll Number */}
                      <td className="px-4 py-3.5 text-center text-xs">
                        {enrolment?.roll_number ? (
                          <span className="font-mono font-bold text-foreground">{enrolment.roll_number}</span>
                        ) : (
                          <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-muted text-muted-foreground">
                            Unassigned
                          </span>
                        )}
                      </td>

                      {/* Gender */}
                      <td className="px-4 py-3.5 text-center text-xs text-muted-foreground">
                        {student.gender === 'MALE'
                          ? 'Male'
                          : student.gender === 'FEMALE'
                          ? 'Female'
                          : student.gender === 'OTHER'
                          ? 'Other'
                          : '—'}
                      </td>

                      {/* Status */}
                      <td className="px-4 py-3.5 text-center">
                        {getStatusBadge(student.status)}
                      </td>

                      {/* Actions */}
                      <td className="px-5 py-3.5 text-right space-x-2">
                        <Link
                          to={`/students/${student.id}`}
                          className="text-xs font-semibold text-primary hover:text-primary"
                        >
                          View
                        </Link>
                        {canModify && (
                          <Link
                            to={`/students/${student.id}/edit`}
                            className="text-xs font-semibold text-muted-foreground hover:text-foreground"
                          >
                            Edit
                          </Link>
                        )}
                        {canModify && (student.status === 'ACTIVE' ? (
                          <button
                            type="button"
                            onClick={() => {
                              if (window.confirm(`Deactivate student '${student.full_name}'?`)) {
                                statusMutation.mutate({ id: student.id, newStatus: 'INACTIVE' })
                              }
                            }}
                            className="text-xs font-semibold text-amber-600 hover:text-amber-800"
                          >
                            Deactivate
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => {
                              if (window.confirm(`Reactivate student '${student.full_name}'?`)) {
                                statusMutation.mutate({ id: student.id, newStatus: 'ACTIVE' })
                              }
                            }}
                            className="text-xs font-semibold text-primary hover:text-primary"
                          >
                            Activate
                          </button>
                        ))}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Footer */}
        {totalPages > 1 && (
          <div className="px-5 py-3 border-t border-border bg-muted/50 flex items-center justify-between text-xs">
            <span className="text-muted-foreground">
              Showing page <span className="font-semibold text-foreground">{page}</span> of{' '}
              <span className="font-semibold text-foreground">{totalPages}</span> ({totalCount} total)
            </span>
            <div className="flex items-center space-x-2">
              <Button
                variant="secondary"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="py-1 px-3 text-xs"
              >
                Previous
              </Button>
              <Button
                variant="secondary"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                className="py-1 px-3 text-xs"
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </div>

      <RollNumberAssignModal
        isOpen={isRollModalOpen}
        onClose={() => setIsRollModalOpen(false)}
        academicYearId={selectedYearId}
        academicClassId={selectedClassId}
        sectionId={selectedSectionId}
        yearName={selectedYear?.name}
        className={selectedClass?.class_grade_name}
        sectionName={selectedSection?.name}
      />
    </div>
  )
}

export default StudentListPage
