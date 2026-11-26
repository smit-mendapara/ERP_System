import { useState, useMemo } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import staffApi from '../api/staffApi'
import { academicsApi } from '../../academics/api/academicsApi'
import Button from '@/components/ui/AppButton'
import Modal from '@/components/ui/AppModal'
import Alert from '@/components/ui/AppAlert'

import AppSelect from '@/components/ui/AppSelect'
export default function TeacherAssignmentTab() {
  const queryClient = useQueryClient()
  const [assignmentType, setAssignmentType] = useState('class_teacher') // 'class_teacher' or 'subject_teacher'
  const [selectedYearId, setSelectedYearId] = useState('')
  const [filterClassId, setFilterClassId] = useState('')
  const [filterTeacherId, setFilterTeacherId] = useState('')

  // Modals
  const [classModalOpen, setClassModalOpen] = useState(false)
  const [subjectModalOpen, setSubjectModalOpen] = useState(false)

  // Form states
  const [classTeacherForm, setClassTeacherForm] = useState({ section: '', teacher: '' })
  const [subjectTeacherForm, setSubjectTeacherForm] = useState({
    academic_class: '',
    section: '',
    subject: '',
    teacher: '',
  })

  const [message, setMessage] = useState({ type: '', text: '' })

  // 1. Fetch Academic Years
  const { data: academicYears = [] } = useQuery({
    queryKey: ['academic-years'],
    queryFn: () => academicsApi.getAcademicYears(),
  })

  // Determine active year if not explicitly chosen
  const activeYearId = useMemo(() => {
    if (selectedYearId) return selectedYearId
    const active = academicYears.find((y) => y.is_active) || academicYears[0]
    return active?.id || ''
  }, [academicYears, selectedYearId])

  // 2. Fetch Academic Classes in this year
  const { data: academicClasses = [] } = useQuery({
    queryKey: ['academic-classes', activeYearId],
    queryFn: () => academicsApi.getAcademicClasses(activeYearId),
    enabled: !!activeYearId,
  })

  // 3. Fetch Teaching Staff members
  const { data: teachingStaffResponse } = useQuery({
    queryKey: ['staff-teaching'],
    queryFn: () => staffApi.getStaffMembers({ is_teaching: 'true', is_active: 'true' }),
  })
  const teachingStaff = teachingStaffResponse?.results || teachingStaffResponse || []

  // 4. Fetch Class Teacher Assignments
  const { data: classTeacherAssignments = [], isLoading: ctLoading } = useQuery({
    queryKey: ['class-teacher-assignments', activeYearId, filterTeacherId],
    queryFn: () =>
      staffApi.getClassTeachers({
        academic_year: activeYearId,
        teacher: filterTeacherId || undefined,
      }),
    enabled: !!activeYearId,
  })

  // 5. Fetch Subject Teacher Assignments
  const { data: subjectTeacherAssignments = [], isLoading: stLoading } = useQuery({
    queryKey: ['subject-teacher-assignments', activeYearId, filterClassId, filterTeacherId],
    queryFn: () =>
      staffApi.getSubjectTeachers({
        academic_year: activeYearId,
        academic_class: filterClassId || undefined,
        teacher: filterTeacherId || undefined,
      }),
    enabled: !!activeYearId,
  })

  // Dependent dropdown queries for Subject Teacher Modal
  const { data: modalSections = [] } = useQuery({
    queryKey: ['sections', subjectTeacherForm.academic_class],
    queryFn: () => academicsApi.getSections(subjectTeacherForm.academic_class),
    enabled: !!subjectTeacherForm.academic_class,
  })

  const { data: modalClassSubjects = [], isLoading: modalClassSubjectsLoading } = useQuery({
    queryKey: ['class-subjects', subjectTeacherForm.academic_class],
    queryFn: () =>
      academicsApi.getClassSubjects({
        academic_class: subjectTeacherForm.academic_class,
        is_active: 'true',
      }),
    enabled: !!subjectTeacherForm.academic_class,
  })

  // Query all sections for the active classes using TanStack Query
  const { data: allYearSections = [] } = useQuery({
    queryKey: ['all-year-sections', activeYearId, academicClasses.map((c) => c.id).join(',')],
    queryFn: async () => {
      if (!academicClasses.length) return []
      const promises = academicClasses.map((ac) => academicsApi.getSections(ac.id))
      const results = await Promise.all(promises)
      return results.flatMap((secList, idx) => {
        const cls = academicClasses[idx]
        return (secList || []).map((s) => ({
          ...s,
          className: cls.class_grade_name || cls.class_grade?.name || 'Class',
        }))
      })
    },
    enabled: academicClasses.length > 0,
  })

  // Class Teacher Mutation
  const assignClassTeacherMutation = useMutation({
    mutationFn: (data) =>
      staffApi.assignClassTeacher({
        academic_year: activeYearId,
        section: data.section,
        teacher: data.teacher,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries(['class-teacher-assignments'])
      setMessage({ type: 'success', text: 'Class teacher assigned successfully!' })
      setClassModalOpen(false)
      setTimeout(() => setMessage({ type: '', text: '' }), 3000)
    },
    onError: (err) => {
      const detail = err.response?.data
      setMessage({
        type: 'danger',
        text: typeof detail === 'object' ? Object.values(detail).flat().join(', ') : err.message,
      })
    },
  })

  const removeClassTeacherMutation = useMutation({
    mutationFn: (id) => staffApi.deleteClassTeacher(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['class-teacher-assignments'])
      setMessage({ type: 'success', text: 'Class teacher assignment removed.' })
      setTimeout(() => setMessage({ type: '', text: '' }), 3000)
    },
  })

  // Subject Teacher Mutation
  const assignSubjectTeacherMutation = useMutation({
    mutationFn: (data) =>
      staffApi.assignSubjectTeacher({
        academic_year: activeYearId,
        academic_class: data.academic_class,
        section: data.section,
        subject: data.subject,
        teacher: data.teacher,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries(['subject-teacher-assignments'])
      setMessage({ type: 'success', text: 'Subject teacher assigned successfully!' })
      setSubjectModalOpen(false)
      setTimeout(() => setMessage({ type: '', text: '' }), 3000)
    },
    onError: (err) => {
      const detail = err.response?.data
      setMessage({
        type: 'danger',
        text: typeof detail === 'object' ? Object.values(detail).flat().join(', ') : err.message,
      })
    },
  })

  const removeSubjectTeacherMutation = useMutation({
    mutationFn: (id) => staffApi.deleteSubjectTeacher(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['subject-teacher-assignments'])
      setMessage({ type: 'success', text: 'Subject teacher assignment removed.' })
      setTimeout(() => setMessage({ type: '', text: '' }), 3000)
    },
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-lg font-bold text-foreground">Academic Teacher Assignments</h2>
          <p className="text-sm text-muted-foreground">
            Allocate Section Class Teachers and Subject Educators isolated by Academic Year.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <AppSelect
            value={activeYearId}
            onChange={(e) => setSelectedYearId(e.target.value)}
            className="text-xs font-semibold rounded-lg border border-border bg-background py-2 px-3 text-foreground shadow-xs"
          >
            {academicYears.map((y) => (
              <option key={y.id} value={y.id}>
                {y.name} {y.is_active ? '(Active Session)' : ''}
              </option>
            ))}
          </AppSelect>

          {assignmentType === 'class_teacher' ? (
            <Button
              onClick={() => {
                setClassTeacherForm({ section: '', teacher: '' })
                setClassModalOpen(true)
              }}
              size="sm"
            >
              + Assign Class Teacher
            </Button>
          ) : (
            <Button
              onClick={() => {
                setSubjectTeacherForm({ academic_class: '', section: '', subject: '', teacher: '' })
                setSubjectModalOpen(true)
              }}
              size="sm"
            >
              + Assign Subject Teacher
            </Button>
          )}
        </div>
      </div>

      {message.text && <Alert variant={message.type}>{message.text}</Alert>}

      {/* Tabs */}
      <div className="flex border-b border-border gap-4">
        <button
          onClick={() => setAssignmentType('class_teacher')}
          className={`py-2 px-1 text-sm font-semibold border-b-2 cursor-pointer ${
            assignmentType === 'class_teacher'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Class Teachers ({classTeacherAssignments.length})
        </button>
        <button
          onClick={() => setAssignmentType('subject_teacher')}
          className={`py-2 px-1 text-sm font-semibold border-b-2 cursor-pointer ${
            assignmentType === 'subject_teacher'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Subject Teachers ({subjectTeacherAssignments.length})
        </button>
      </div>

      {/* Filter bar */}
      <div className="bg-muted/50 p-3 rounded-lg border border-border flex flex-wrap gap-3 items-center text-xs">
        <span className="font-semibold text-muted-foreground uppercase">Filters:</span>

        {assignmentType === 'subject_teacher' && (
          <AppSelect
            value={filterClassId}
            onChange={(e) => setFilterClassId(e.target.value)}
            className="bg-background border border-border rounded-md px-2.5 py-1.5"
          >
            <option value="">All Classes</option>
            {academicClasses.map((c) => (
              <option key={c.id} value={c.id}>
                {c.class_grade_name || c.class_grade?.name || 'Class'}
              </option>
            ))}
          </AppSelect>
        )}

        <AppSelect
          value={filterTeacherId}
          onChange={(e) => setFilterTeacherId(e.target.value)}
          className="bg-background border border-border rounded-md px-2.5 py-1.5"
        >
          <option value="">All Teachers</option>
          {teachingStaff.map((t) => (
            <option key={t.id} value={t.id}>
              {t.full_name} ({t.employee_id})
            </option>
          ))}
        </AppSelect>

        {(filterClassId || filterTeacherId) && (
          <button
            onClick={() => {
              setFilterClassId('')
              setFilterTeacherId('')
            }}
            className="text-primary hover:underline cursor-pointer"
          >
            Reset Filters
          </button>
        )}
      </div>

      {/* Content */}
      {assignmentType === 'class_teacher' ? (
        <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs">
          <table className="w-full text-left text-sm text-foreground">
            <thead className="bg-muted/50 border-b border-border text-xs font-semibold text-muted-foreground uppercase">
              <tr>
                <th className="px-5 py-3">Class & Grade</th>
                <th className="px-5 py-3">Section</th>
                <th className="px-5 py-3">Assigned Class Teacher</th>
                <th className="px-5 py-3">Employee ID</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ctLoading ? (
                <tr>
                  <td colSpan={5} className="text-center py-8 text-muted-foreground">Loading assignments...</td>
                </tr>
              ) : classTeacherAssignments.length === 0 ? (
                <tr>
                  <td colSpan={5} className="text-center py-8 text-muted-foreground">
                    No class teacher assignments found for this academic session.
                  </td>
                </tr>
              ) : (
                classTeacherAssignments.map((cta) => (
                  <tr key={cta.id} className="hover:bg-muted/50">
                    <td className="px-5 py-3.5 font-semibold text-foreground">{cta.class_name}</td>
                    <td className="px-5 py-3.5 font-medium">
                      <span className="px-2 py-0.5 bg-muted border border-border rounded text-xs font-semibold">
                        Section {cta.section_name}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 font-semibold text-primary">{cta.teacher_name}</td>
                    <td className="px-5 py-3.5 font-mono text-xs text-muted-foreground">{cta.teacher_employee_id}</td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        onClick={() => removeClassTeacherMutation.mutate(cta.id)}
                        className="text-destructive hover:text-red-800 text-xs font-semibold cursor-pointer"
                      >
                        Unassign
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs">
          <table className="w-full text-left text-sm text-foreground">
            <thead className="bg-muted/50 border-b border-border text-xs font-semibold text-muted-foreground uppercase">
              <tr>
                <th className="px-5 py-3">Class & Grade</th>
                <th className="px-5 py-3">Section</th>
                <th className="px-5 py-3">Subject</th>
                <th className="px-5 py-3">Subject Teacher</th>
                <th className="px-5 py-3">Employee ID</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {stLoading ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-muted-foreground">Loading assignments...</td>
                </tr>
              ) : subjectTeacherAssignments.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-muted-foreground">
                    No subject teacher assignments found for this academic session.
                  </td>
                </tr>
              ) : (
                subjectTeacherAssignments.map((sta) => (
                  <tr key={sta.id} className="hover:bg-muted/50">
                    <td className="px-5 py-3.5 font-semibold text-foreground">{sta.class_name}</td>
                    <td className="px-5 py-3.5 font-medium">
                      <span className="px-2 py-0.5 bg-muted border border-border rounded text-xs font-semibold">
                        Section {sta.section_name}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 font-medium text-foreground">
                      {sta.subject_name} <span className="font-mono text-xs text-muted-foreground">({sta.subject_code})</span>
                    </td>
                    <td className="px-5 py-3.5 font-semibold text-primary">{sta.teacher_name}</td>
                    <td className="px-5 py-3.5 font-mono text-xs text-muted-foreground">{sta.teacher_employee_id}</td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        onClick={() => removeSubjectTeacherMutation.mutate(sta.id)}
                        className="text-destructive hover:text-red-800 text-xs font-semibold cursor-pointer"
                      >
                        Unassign
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Class Teacher Modal */}
      <Modal
        isOpen={classModalOpen}
        onClose={() => setClassModalOpen(false)}
        title="Assign Section Class Teacher"
      >
        <form
          onSubmit={(e) => {
            e.preventDefault()
            assignClassTeacherMutation.mutate(classTeacherForm)
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Target Section</label>
            <AppSelect
              value={classTeacherForm.section}
              onChange={(e) => setClassTeacherForm({ ...classTeacherForm, section: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              required
            >
              <option value="">— Select Section —</option>
              {allYearSections.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.className} - Section {s.name}
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Teaching Staff Member</label>
            <AppSelect
              value={classTeacherForm.teacher}
              onChange={(e) => setClassTeacherForm({ ...classTeacherForm, teacher: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              required
            >
              <option value="">— Select Teacher —</option>
              {teachingStaff.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.full_name} ({t.employee_id}) - {t.category_name}
                </option>
              ))}
            </AppSelect>
          </div>

          <div className="bg-amber-50 p-3 rounded-lg border border-amber-200 text-xs text-amber-800">
            Note: At most one Class Teacher is allowed per section per academic year. Assigning a new teacher will reallocate the section.
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-border">
            <Button type="button" variant="secondary" onClick={() => setClassModalOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={assignClassTeacherMutation.isPending}>
              {assignClassTeacherMutation.isPending ? 'Assigning...' : 'Confirm Assignment'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Subject Teacher Modal */}
      <Modal
        isOpen={subjectModalOpen}
        onClose={() => setSubjectModalOpen(false)}
        title="Assign Subject Teacher"
      >
        <form
          onSubmit={(e) => {
            e.preventDefault()
            assignSubjectTeacherMutation.mutate(subjectTeacherForm)
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Academic Class</label>
            <AppSelect
              value={subjectTeacherForm.academic_class}
              onChange={(e) =>
                setSubjectTeacherForm({
                  ...subjectTeacherForm,
                  academic_class: e.target.value,
                  section: '',
                  subject: '',
                })
              }
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              required
            >
              <option value="">— Select Class —</option>
              {academicClasses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.class_grade_name || c.class_grade?.name || 'Class'}
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Class Section</label>
            <AppSelect
              value={subjectTeacherForm.section}
              onChange={(e) => setSubjectTeacherForm({ ...subjectTeacherForm, section: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              disabled={!subjectTeacherForm.academic_class}
              required
            >
              <option value="">— Select Section —</option>
              {modalSections.map((s) => (
                <option key={s.id} value={s.id}>
                  Section {s.name}
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Offered Subject</label>
            <AppSelect
              value={subjectTeacherForm.subject}
              onChange={(e) => setSubjectTeacherForm({ ...subjectTeacherForm, subject: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              disabled={!subjectTeacherForm.academic_class || modalClassSubjectsLoading}
              required
            >
              <option value="">
                {!subjectTeacherForm.academic_class
                  ? '— Select Class First —'
                  : modalClassSubjectsLoading
                  ? 'Loading subjects...'
                  : modalClassSubjects.length === 0
                  ? 'No subjects allocated to this class'
                  : '— Select Subject —'}
              </option>
              {modalClassSubjects.map((cs) => (
                <option key={cs.subject || cs.subject_id || cs.id} value={cs.subject || cs.subject_id}>
                  {cs.subject_name} ({cs.subject_code}) - {cs.subject_type_display || cs.subject_type}
                </option>
              ))}
            </AppSelect>
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Teaching Staff Member</label>
            <AppSelect
              value={subjectTeacherForm.teacher}
              onChange={(e) => setSubjectTeacherForm({ ...subjectTeacherForm, teacher: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              required
            >
              <option value="">— Select Teacher —</option>
              {teachingStaff.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.full_name} ({t.employee_id}) - {t.category_name}
                </option>
              ))}
            </AppSelect>
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-border">
            <Button type="button" variant="secondary" onClick={() => setSubjectModalOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={assignSubjectTeacherMutation.isPending}>
              {assignSubjectTeacherMutation.isPending ? 'Assigning...' : 'Confirm Assignment'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
