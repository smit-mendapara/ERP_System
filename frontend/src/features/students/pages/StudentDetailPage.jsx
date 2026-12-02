import { useState } from 'react'
import { useParams, Link, useLocation } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../auth/context/AuthContext'
import studentsApi from '../api/studentsApi'
import academicsApi from '../../academics/api/academicsApi'
import { promotionsApi } from '../../promotions/api/promotionsApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Badge from '@/components/ui/AppBadge'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'
import SingleInvitationModal from '../../../components/ui/SingleInvitationModal'
import StudentGuardiansSection from '../../guardians/components/StudentGuardiansSection'

import AppSelect from '@/components/ui/AppSelect'
const enrolmentSchema = z.object({
  academic_year: z.string().min(1, 'Academic year is required'),
  academic_class: z.string().min(1, 'Academic class is required'),
  section: z.string().min(1, 'Section is required'),
})

export function StudentDetailPage() {
  const { id } = useParams()
  const location = useLocation()
  const queryClient = useQueryClient()
  const { roles } = useAuth()
  const isSchoolAdmin = roles.some((r) => ['School Admin', 'Admin'].includes(r))
  const isPrincipal = roles.includes('Principal')
  const canModify = isSchoolAdmin || isPrincipal

  const [activeTab, setActiveTab] = useState('overview') // 'overview' | 'history' | 'documents'
  const [feedback, setFeedback] = useState(
    location.state?.message ? { type: 'success', message: location.state.message } : null
  )

  // Enrolment Modal State
  const [isEnrolModalOpen, setIsEnrolModalOpen] = useState(false)
  const [modalYearId, setModalYearId] = useState('')
  const [modalClassId, setModalClassId] = useState('')

  // Document Upload Modal State
  const [isDocModalOpen, setIsDocModalOpen] = useState(false)
  const [docFile, setDocFile] = useState(null)
  const [docType, setDocType] = useState('BIRTH_CERTIFICATE')
  const [docTitle, setDocTitle] = useState('')
  const [docDescription, setDocDescription] = useState('')
  const [docError, setDocError] = useState(null)

  // Certificate Generation Modal State
  const [isCertModalOpen, setIsCertModalOpen] = useState(false)
  const [certType, setCertType] = useState('BONAFIDE_CERTIFICATE')
  const [certReason, setCertReason] = useState('Parent relocation')
  const [certConduct, setCertConduct] = useState('Exemplary and disciplined')
  const [certLeavingDate, setCertLeavingDate] = useState(new Date().toISOString().split('T')[0])
  const [certDues, setCertDues] = useState('Yes, all institutional dues cleared in full')
  const [certPreview, setCertPreview] = useState(null)
  const [certError, setCertError] = useState(null)

  // Portal Invitation Modal State
  const [invitationModalOpen, setInvitationModalOpen] = useState(false)
  const [activeInvitationData, setActiveInvitationData] = useState(null)


  // Fetch Student Detail
  const { data: student, isLoading, isError } = useQuery({
    queryKey: ['student', id],
    queryFn: () => studentsApi.getStudent(id),
  })

  // Fetch Academic Years for Enrolment Modal
  const { data: years = [] } = useQuery({
    queryKey: ['academicYears'],
    queryFn: academicsApi.getAcademicYears,
  })

  // Fetch Academic Classes for modal's selected year
  const { data: modalClasses = [] } = useQuery({
    queryKey: ['academicClasses', modalYearId],
    queryFn: () => academicsApi.getAcademicClasses(modalYearId),
    enabled: Boolean(modalYearId),
  })

  // Fetch Sections for modal's selected class
  const { data: modalSections = [] } = useQuery({
    queryKey: ['sections', modalClassId],
    queryFn: () => academicsApi.getSections(modalClassId),
    enabled: Boolean(modalClassId),
  })

  // Fetch Promotion Decision History
  const { data: promotionHistory = [] } = useQuery({
    queryKey: ['studentPromotionHistory', id],
    queryFn: () => promotionsApi.getStudentPromotionHistory(id),
    enabled: activeTab === 'history',
  })

  // Student Portal Invitation Mutations
  const generateInviteMutation = useMutation({
    mutationFn: (action = 'generate') => studentsApi.manageStudentInvitation(id, action),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      setActiveInvitationData(data)
      setInvitationModalOpen(true)
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to generate student portal invitation.',
      })
    },
  })

  const revokeInviteMutation = useMutation({
    mutationFn: () => studentsApi.manageStudentInvitation(id, 'revoke'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      setFeedback({ type: 'success', message: 'Pending student portal invitation revoked.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to revoke invitation.',
      })
    },
  })

  // Status Change Mutation
  const statusMutation = useMutation({
    mutationFn: (newStatus) => studentsApi.changeStudentStatus(id, newStatus),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      queryClient.invalidateQueries({ queryKey: ['students'] })
      setFeedback({
        type: 'success',
        message: `Student status updated to ${updated.status_display}.`,
      })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to update student status.',
      })
    },
  })

  // Photo Upload Mutation
  const photoMutation = useMutation({
    mutationFn: (file) => {
      const formData = new FormData()
      formData.append('photo', file)
      return studentsApi.uploadStudentPhoto(id, formData)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      queryClient.invalidateQueries({ queryKey: ['students'] })
      setFeedback({ type: 'success', message: 'Student photograph updated.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.photo?.[0] || 'Failed to upload photo.',
      })
    },
  })

  // Enrolment Mutation
  const {
    register: registerEnrolment,
    handleSubmit: handleSubmitEnrolment,
    reset: resetEnrolment,
    formState: { errors: enrolErrors, isSubmitting: isSubmittingEnrolment },
  } = useForm({
    resolver: zodResolver(enrolmentSchema),
  })

  const createEnrolmentMutation = useMutation({
    mutationFn: (data) => studentsApi.createStudentEnrolment(id, data),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      queryClient.invalidateQueries({ queryKey: ['students'] })
      setIsEnrolModalOpen(false)
      resetEnrolment()
      setFeedback({
        type: 'success',
        message: `Enrolled into ${created.academic_class_name} - Section ${created.section_name} (${created.academic_year_name}).`,
      })
    },
    onError: (err) => {
      const detail =
        err.response?.data?.academic_year?.[0] ||
        err.response?.data?.academic_class?.[0] ||
        err.response?.data?.section?.[0] ||
        err.response?.data?.roll_number?.[0] ||
        err.response?.data?.detail ||
        'Failed to create enrolment record.'
      setFeedback({ type: 'danger', message: detail })
    },
  })

  // Document Upload Mutation
  const uploadDocMutation = useMutation({
    mutationFn: (formData) => studentsApi.uploadStudentDocument(id, formData),
    onSuccess: (doc) => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      setIsDocModalOpen(false)
      setDocFile(null)
      setDocTitle('')
      setDocDescription('')
      setDocError(null)
      setFeedback({
        type: 'success',
        message: `Document '${doc.title}' uploaded successfully.`,
      })
    },
    onError: (err) => {
      const detail =
        err.response?.data?.file?.[0] ||
        err.response?.data?.detail ||
        'Failed to upload document.'
      setDocError(detail)
    },
  })

  // Delete Document Mutation
  const deleteDocMutation = useMutation({
    mutationFn: (docId) => studentsApi.deleteStudentDocument(id, docId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      setFeedback({ type: 'success', message: 'Document deleted.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to delete document.',
      })
    },
  })

  // Certificate Preview Mutation
  const previewCertMutation = useMutation({
    mutationFn: () => {
      const additional_data = {
        reason_for_leaving: certReason,
        conduct_remarks: certConduct,
        date_of_leaving: certLeavingDate,
        dues_cleared: certDues,
      }
      return studentsApi.previewStudentCertificate(id, {
        certificate_type: certType,
        additional_data,
      })
    },
    onSuccess: (data) => {
      setCertPreview(data)
      setCertError(null)
    },
    onError: (err) => {
      setCertError(err.response?.data?.detail || 'Failed to preview certificate.')
    },
  })

  // Certificate Generate Mutation
  const generateCertMutation = useMutation({
    mutationFn: () => {
      const additional_data = {
        reason_for_leaving: certReason,
        conduct_remarks: certConduct,
        date_of_leaving: certLeavingDate,
        dues_cleared: certDues,
      }
      return studentsApi.generateStudentCertificate(id, {
        certificate_type: certType,
        additional_data,
      })
    },
    onSuccess: (doc) => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      setIsCertModalOpen(false)
      setCertPreview(null)
      setCertError(null)
      setFeedback({
        type: 'success',
        message: `Certificate '${doc.title}' generated and archived in vault successfully!`,
      })
    },
    onError: (err) => {
      setCertError(err.response?.data?.detail || 'Failed to generate certificate.')
    },
  })


  if (isLoading) {
    return (
      <div className="py-20 text-center text-sm text-muted-foreground">
        <div className="h-8 w-8 border-3 border-primary/30 border-t-indigo-600 rounded-full animate-spin mx-auto mb-3"></div>
        Loading student dossier...
      </div>
    )
  }

  if (isError || !student) {
    return (
      <div className="py-16 text-center space-y-4">
        <h2 className="text-xl font-bold text-foreground">Student Record Not Found</h2>
        <p className="text-sm text-muted-foreground">The requested student identity does not exist.</p>
        <Link
          to="/students"
          className="inline-block px-4 py-2 text-sm font-semibold text-white bg-primary rounded-xl"
        >
          Return to Directory
        </Link>
      </div>
    )
  }

  const initial = student.first_name ? student.first_name.charAt(0).toUpperCase() : 'S'
  const currentEnrolment = student.current_enrolment
  const enrolments = student.enrolments || []
  const documents = student.documents || []
  const guardians = student.guardians || []

  const handlePhotoSelect = (e) => {
    const file = e.target.files?.[0]
    if (file) {
      photoMutation.mutate(file)
    }
  }

  const handleUploadDocumentSubmit = (e) => {
    e.preventDefault()
    setDocError(null)
    if (!docFile) {
      setDocError('Please select a file to upload.')
      return
    }

    const formData = new FormData()
    formData.append('file', docFile)
    formData.append('document_type', docType)
    formData.append('title', docTitle.trim() || docFile.name)
    formData.append('description', docDescription.trim())

    uploadDocMutation.mutate(formData)
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Breadcrumb Navigation */}
      <div className="flex items-center space-x-2 text-sm text-muted-foreground">
        <Link to="/students" className="hover:text-primary transition">
          Students
        </Link>
        <span>/</span>
        <span className="font-semibold text-foreground">{student.full_name}</span>
      </div>

      {feedback && (
        <Alert variant={feedback.type} onClose={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {/* Profile Header Card */}
      <div className="bg-background p-6 rounded-2xl border border-border shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="flex items-start sm:items-center space-x-5">
          {/* Avatar / Photo with upload action */}
          <div className="relative group shrink-0">
            {student.photo ? (
              <img
                src={student.photo}
                alt={student.full_name}
                className="h-20 w-20 rounded-2xl object-cover border-2 border-border shadow-xs"
              />
            ) : (
              <div className="h-20 w-20 rounded-2xl bg-primary/15 text-primary font-extrabold text-2xl flex items-center justify-center border-2 border-primary/30 shadow-xs">
                {initial}
              </div>
            )}
            <label
              htmlFor="photo-upload"
              className="absolute inset-0 bg-slate-900/60 rounded-2xl flex items-center justify-center text-white text-xs font-semibold opacity-0 group-hover:opacity-100 transition cursor-pointer"
            >
              Change
            </label>
            <input
              id="photo-upload"
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handlePhotoSelect}
            />
          </div>

          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-muted text-foreground border border-border">
                {student.admission_number}
              </span>
              <Badge variant={student.status === 'ACTIVE' ? 'success' : student.status === 'GRADUATED' ? 'primary' : 'neutral'}>
                {student.status_display}
              </Badge>
            </div>
            <h1 className="text-2xl font-extrabold text-foreground tracking-tight">
              {student.full_name}
            </h1>
            <p className="text-xs text-muted-foreground">
              {currentEnrolment
                ? `Currently in ${currentEnrolment.academic_class_name} - Section ${currentEnrolment.section_name} (${currentEnrolment.academic_year_name})`
                : 'No active academic year placement recorded.'}
            </p>
          </div>
        </div>

        {/* Quick Profile Actions */}
        {canModify && (
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to={`/students/${student.id}/edit`}
              className="px-4 py-2 text-sm font-semibold text-foreground bg-muted hover:bg-muted rounded-xl transition"
            >
              Edit Profile
            </Link>
            {student.status === 'ACTIVE' ? (
              <Button
                variant="danger"
                onClick={() => {
                  if (window.confirm(`Deactivate student '${student.full_name}'?`)) {
                    statusMutation.mutate('INACTIVE')
                  }
                }}
                className="text-xs py-2 px-3.5"
              >
                Deactivate
              </Button>
            ) : (
              <Button
                variant="primary"
                onClick={() => {
                  if (window.confirm(`Reactivate student '${student.full_name}'?`)) {
                    statusMutation.mutate('ACTIVE')
                  }
                }}
                className="text-xs py-2 px-3.5"
              >
                Reactivate Student
              </Button>
            )}
          </div>
        )}
      </div>

      {/* Tabs Navigation */}
      <div className="border-b border-border">
        <nav className="flex space-x-6" aria-label="Tabs">
          {[
            { id: 'overview', label: 'Student Dossier & Placement' },
            { id: 'history', label: `Academic Enrolment History (${enrolments.length})` },
            { id: 'documents', label: `Confidential Documents (${documents.length})` },
            { id: 'guardians', label: `Guardians & Family (${guardians.length})` },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer ${activeTab === tab.id
                ? 'border-primary text-primary font-semibold'
                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
                }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* =================================================================== */}
      {/* TAB 1: OVERVIEW DOSSIER                                             */}
      {/* =================================================================== */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Current Academic Placement */}
          <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
            <h3 className="font-bold text-foreground text-base border-b border-border pb-2">
              Academic Placement
            </h3>
            {currentEnrolment ? (
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-xs text-muted-foreground block font-medium">Academic Year</span>
                  <span className="font-semibold text-foreground">{currentEnrolment.academic_year_name}</span>
                </div>
                <div>
                  <span className="text-xs text-muted-foreground block font-medium">Class Offering</span>
                  <span className="font-semibold text-foreground">{currentEnrolment.academic_class_name}</span>
                </div>
                <div>
                  <span className="text-xs text-muted-foreground block font-medium">Section Cohort</span>
                  <span className="font-semibold text-foreground">Section {currentEnrolment.section_name}</span>
                </div>
                <div>
                  <span className="text-xs text-muted-foreground block font-medium">Roll Number</span>
                  <span className="font-semibold text-foreground">{currentEnrolment.roll_number || '—'}</span>
                </div>
              </div>
            ) : (
              <div className="py-6 text-center text-sm text-muted-foreground">
                <p>No current academic enrolment recorded.</p>
                {canModify && (
                  <button
                    type="button"
                    onClick={() => {
                      setActiveTab('history')
                      setIsEnrolModalOpen(true)
                    }}
                    className="mt-2 text-xs font-semibold text-primary hover:underline"
                  >
                    + Add Enrolment
                  </button>
                )}
              </div>
            )}
          </div>

          {/* Personal Information */}
          <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
            <h3 className="font-bold text-foreground text-base border-b border-border pb-2">
              Personal Attributes
            </h3>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Date of Birth</span>
                <span className="font-semibold text-foreground">{student.date_of_birth}</span>
              </div>
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Gender</span>
                <span className="font-semibold text-foreground">{student.gender_display}</span>
              </div>
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Blood Group</span>
                <span className="font-semibold text-foreground">{student.blood_group_display}</span>
              </div>
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Account Status</span>
                <span className="font-semibold text-foreground">{student.status_display}</span>
              </div>
            </div>
          </div>

          {/* Contact Details & Address */}
          <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
            <h3 className="font-bold text-foreground text-base border-b border-border pb-2">
              Contact & Address
            </h3>
            <div className="space-y-3 text-sm">
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Primary Mobile</span>
                <span className="font-semibold text-foreground">{student.mobile_number || '—'}</span>
              </div>
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Email Address</span>
                <span className="font-semibold text-foreground">{student.email || '—'}</span>
              </div>
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Residential Address</span>
                <p className="text-foreground font-medium">
                  {[student.address_line1, student.address_line2, student.city, student.state, student.postal_code]
                    .filter(Boolean)
                    .join(', ') || 'No address on file'}
                </p>
              </div>
            </div>
          </div>

          {/* Emergency Contact */}
          <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
            <h3 className="font-bold text-foreground text-base border-b border-border pb-2">
              Emergency Contact
            </h3>
            <div className="space-y-3 text-sm">
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Contact Person Name</span>
                <span className="font-semibold text-foreground">{student.emergency_contact_name || '—'}</span>
              </div>
              <div>
                <span className="text-xs text-muted-foreground block font-medium">Emergency Phone Number</span>
                <span className="font-semibold text-foreground">{student.emergency_contact_number || '—'}</span>
              </div>
            </div>
          </div>

          {/* Portal Login & Invitation Status */}
          <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-2">
              <h3 className="font-bold text-foreground text-base">Student Portal Login &amp; Invitation</h3>
              {student.has_login ? (
                <Badge variant="success">Active</Badge>
              ) : (
                <Badge variant="neutral">Not Linked</Badge>
              )}
            </div>

            {student.has_login ? (
              <div className="space-y-2 text-sm">
                <div>
                  <span className="text-xs text-muted-foreground block font-medium">Portal Username</span>
                  <span className="font-mono font-semibold text-foreground">@{student.username}</span>
                </div>
                <p className="text-xs text-muted-foreground">
                  This student has an active portal account and can log in to view certificates, library borrowings, notices, and events.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-muted-foreground font-medium">Latest Invitation:</span>
                  <span className="font-semibold text-foreground">
                    {student.latest_invitation?.status || 'No invitation issued'}
                  </span>
                </div>
                {student.latest_invitation?.expires_at && (
                  <p className="text-xs text-muted-foreground">
                    Expires: {new Date(student.latest_invitation.expires_at).toLocaleString()}
                  </p>
                )}
                <div className="flex flex-wrap gap-2 pt-1">
                  <Button
                    type="button"
                    variant="primary"
                    onClick={() =>
                      generateInviteMutation.mutate(
                        student.latest_invitation?.status === 'PENDING' ? 'regenerate' : 'generate'
                      )
                    }
                    disabled={generateInviteMutation.isPending}
                    className="text-xs py-1.5 px-3"
                  >
                    {generateInviteMutation.isPending
                      ? 'Generating...'
                      : student.latest_invitation?.status === 'PENDING'
                        ? 'Regenerate Invite Link'
                        : 'Generate Invite Link'}
                  </Button>
                  {student.latest_invitation?.status === 'PENDING' && (
                    <Button
                      type="button"
                      variant="secondary"
                      onClick={() => revokeInviteMutation.mutate()}
                      disabled={revokeInviteMutation.isPending}
                      className="text-xs py-1.5 px-3 text-rose-700 border-rose-200 hover:bg-rose-50"
                    >
                      {revokeInviteMutation.isPending ? 'Revoking...' : 'Revoke'}
                    </Button>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {activeInvitationData && (
        <SingleInvitationModal
          isOpen={invitationModalOpen}
          onClose={() => setInvitationModalOpen(false)}
          title="Student Portal Invitation Link"
          personLabel="Student"
          personName={student.full_name}
          identifier={student.admission_number}
          invitation={activeInvitationData}
          invitePathPrefix="/student-invite"
          onRegenerate={() => generateInviteMutation.mutate('regenerate')}
        />
      )}

      {/* =================================================================== */}
      {/* TAB 2: ACADEMIC ENROLMENT HISTORY                                   */}
      {/* =================================================================== */}
      {activeTab === 'history' && (
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-border">
            <div>
              <h3 className="font-bold text-foreground text-base">Academic Enrolment Timeline</h3>
              <p className="text-xs text-muted-foreground">
                Preserved historical record of class placements across academic years.
              </p>
            </div>
            {canModify && (
              <Button
                variant="primary"
                onClick={() => {
                  const activeYear = years.find((y) => y.is_active) || years[0]
                  setModalYearId(activeYear?.id || '')
                  setIsEnrolModalOpen(true)
                }}
                className="text-xs py-2 px-3"
              >
                + Add Enrolment
              </Button>
            )}
          </div>

          {enrolments.length === 0 ? (
            <div className="py-12 text-center text-sm text-muted-foreground">
              No academic year enrolments recorded yet for this student.
            </div>
          ) : (
            <div className="overflow-x-auto border border-border rounded-xl">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-muted/50 text-foreground">
                  <tr>
                    <th className="px-4 py-3 text-left font-semibold">Academic Year</th>
                    <th className="px-4 py-3 text-left font-semibold">Class Grade</th>
                    <th className="px-4 py-3 text-left font-semibold">Section</th>
                    <th className="px-4 py-3 text-center font-semibold">Roll Number</th>
                    <th className="px-4 py-3 text-left font-semibold">Enrolment Date</th>
                    <th className="px-4 py-3 text-center font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-background">
                  {enrolments.map((enrol) => (
                    <tr key={enrol.id} className="hover:bg-muted/50">
                      <td className="px-4 py-3 font-semibold text-foreground">{enrol.academic_year_name}</td>
                      <td className="px-4 py-3 text-foreground font-medium">{enrol.academic_class_name}</td>
                      <td className="px-4 py-3 text-muted-foreground">Section {enrol.section_name}</td>
                      <td className="px-4 py-3 text-center font-mono text-xs">{enrol.roll_number || '—'}</td>
                      <td className="px-4 py-3 text-muted-foreground">{enrol.enrolment_date}</td>
                      <td className="px-4 py-3 text-center">
                        <Badge variant={enrol.status === 'ACTIVE' ? 'success' : 'neutral'}>
                          {enrol.status_display}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Promotion Decision Audit History */}
          <div className="pt-6 border-t border-border space-y-3">
            <div>
              <h4 className="font-bold text-foreground text-sm">Promotion Decisions & Academic Progression History</h4>
              <p className="text-xs text-muted-foreground">
                Permanent, auditable record of promotions, retentions, transfers, and post-promotion decision changes.
              </p>
            </div>

            {promotionHistory.length === 0 ? (
              <p className="text-xs text-muted-foreground italic py-2">
                No promotion transition history recorded for this student yet.
              </p>
            ) : (
              <div className="overflow-x-auto border border-border rounded-xl">
                <table className="min-w-full divide-y divide-slate-200 text-xs">
                  <thead className="bg-muted/50 text-foreground font-semibold">
                    <tr>
                      <th className="px-3 py-2 text-left">Date</th>
                      <th className="px-3 py-2 text-left">Action Type</th>
                      <th className="px-3 py-2 text-left">From Session</th>
                      <th className="px-3 py-2 text-left">To Session</th>
                      <th className="px-3 py-2 text-left">Decision & Placement</th>
                      <th className="px-3 py-2 text-left">Reason</th>
                      <th className="px-3 py-2 text-left">Recorded By</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-background">
                    {promotionHistory.map((h) => (
                      <tr key={h.id} className="hover:bg-muted/50">
                        <td className="px-3 py-2 text-muted-foreground whitespace-nowrap">
                          {new Date(h.created_at).toLocaleDateString()}
                        </td>
                        <td className="px-3 py-2">
                          <span
                            className={`inline-block px-2 py-0.5 rounded text-[10px] font-bold ${h.action_type === 'POST_PROMOTION_CHANGE'
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-primary/15 text-primary'
                              }`}
                          >
                            {h.action_type === 'POST_PROMOTION_CHANGE' ? 'Post-Promotion Change' : 'Initial Confirmation'}
                          </span>
                        </td>
                        <td className="px-3 py-2 text-foreground">
                          {h.source_class_name} - {h.source_section_name} ({h.source_academic_year_name})
                        </td>
                        <td className="px-3 py-2 text-foreground">
                          {h.destination_academic_year_name}
                        </td>
                        <td className="px-3 py-2">
                          <span
                            className={`inline-block px-2 py-0.5 rounded text-[10px] font-bold ${h.new_decision === 'PROMOTED'
                              ? 'bg-primary/15 text-primary'
                              : h.new_decision === 'RETAINED'
                                ? 'bg-blue-100 text-blue-800'
                                : h.new_decision === 'TRANSFERRED_OUT'
                                  ? 'bg-purple-100 text-purple-800'
                                  : 'bg-rose-100 text-rose-800'
                              }`}
                          >
                            {h.new_decision}
                          </span>
                          {h.new_destination && <span className="ml-1 text-muted-foreground font-medium">({h.new_destination})</span>}
                        </td>
                        <td className="px-3 py-2 text-muted-foreground max-w-xs truncate" title={h.reason}>
                          {h.reason || '—'}
                        </td>
                        <td className="px-3 py-2 text-muted-foreground whitespace-nowrap">
                          {h.performed_by_name || 'System / Admin'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* =================================================================== */}
      {/* TAB 3: CONFIDENTIAL DOCUMENTS                                       */}
      {/* =================================================================== */}
      {activeTab === 'documents' && (
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-3 border-b border-border">
            <div>
              <h3 className="font-bold text-foreground text-base">Student Document Vault</h3>
              <p className="text-xs text-muted-foreground">
                Official verification archives, uploaded certificates, and system-generated PDF attestations.
              </p>
            </div>
            {canModify && (
              <div className="flex items-center gap-2">
                <Button
                  variant="secondary"
                  onClick={() => setIsDocModalOpen(true)}
                  className="text-xs py-2 px-3"
                >
                  + Upload Document
                </Button>
                <Button
                  variant="primary"
                  onClick={() => {
                    setCertError(null)
                    setCertPreview(null)
                    setIsCertModalOpen(true)
                  }}
                  className="text-xs py-2 px-3"
                >
                  ★ Generate Certificate
                </Button>
              </div>
            )}
          </div>

          {documents.length === 0 ? (
            <div className="py-12 text-center text-sm text-muted-foreground">
              No documents or generated certificates in vault.
            </div>
          ) : (
            <div className="overflow-x-auto border border-border rounded-xl">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-muted/50 text-foreground">
                  <tr>
                    <th className="px-4 py-3 text-left font-semibold">Title</th>
                    <th className="px-4 py-3 text-left font-semibold">Classification</th>
                    <th className="px-4 py-3 text-left font-semibold">Original Filename</th>
                    <th className="px-4 py-3 text-center font-semibold">Size</th>
                    <th className="px-4 py-3 text-left font-semibold">Date</th>
                    <th className="px-4 py-3 text-right font-semibold">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-background">
                  {documents.map((doc) => (
                    <tr key={doc.id} className="hover:bg-muted/50">
                      <td className="px-4 py-3 font-semibold text-foreground">
                        {doc.title}
                        {doc.is_generated && (
                          <span className="ml-2 text-xs font-normal text-primary bg-primary/10 px-2 py-0.5 rounded-md border border-primary/20">
                            v{doc.template_version}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        {doc.is_generated ? (
                          <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-primary/15 text-primary border border-primary/20">
                            Generated Certificate
                          </span>
                        ) : (
                          <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-muted text-foreground">
                            {doc.document_type_display}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-muted-foreground truncate max-w-xs">
                        {doc.original_filename}
                      </td>
                      <td className="px-4 py-3 text-center text-xs text-muted-foreground">
                        {doc.file_size ? `${Math.round(doc.file_size / 1024)} KB` : '—'}
                      </td>
                      <td className="px-4 py-3 text-xs text-muted-foreground">
                        {new Date(doc.uploaded_at).toLocaleDateString()}
                      </td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <a
                          href={doc.download_url}
                          download
                          className="text-xs font-semibold text-primary hover:text-primary"
                        >
                          Download
                        </a>
                        <button
                          type="button"
                          onClick={() => {
                            if (window.confirm(`Delete document '${doc.title}'?`)) {
                              deleteDocMutation.mutate(doc.id)
                            }
                          }}
                          className="text-xs font-semibold text-destructive hover:text-red-800 cursor-pointer"
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* =================================================================== */}
      {/* TAB 4: GUARDIANS & FAMILY                                           */}
      {/* =================================================================== */}
      {activeTab === 'guardians' && (
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs">
          <StudentGuardiansSection
            studentId={student.id}
            studentName={student.full_name}
            familyId={student.family_id}
            familyName={student.family_display_name}
          />
        </div>
      )}

      {/* =================================================================== */}
      {/* MODAL 1: ADD ENROLMENT                                              */}
      {/* =================================================================== */}
      <Modal
        isOpen={isEnrolModalOpen}
        onClose={() => setIsEnrolModalOpen(false)}
        title={`Enroll ${student.full_name} into Academic Class`}
      >
        <form
          onSubmit={handleSubmitEnrolment((data) => createEnrolmentMutation.mutate(data))}
          className="space-y-4"
        >
          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Academic Year *</label>
            <AppSelect
              value={modalYearId}
              onChange={(e) => {
                setModalYearId(e.target.value)
                setModalClassId('')
              }}
              className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-ring"
              {...registerEnrolment('academic_year')}
            >
              <option value="">-- Choose Academic Year --</option>
              {years.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '★ (Active)' : ''}
                </option>
              ))}
            </AppSelect>
            {enrolErrors.academic_year && (
              <p className="mt-1 text-xs text-destructive">{enrolErrors.academic_year.message}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Class Grade *</label>
            <AppSelect
              value={modalClassId}
              onChange={(e) => setModalClassId(e.target.value)}
              disabled={!modalYearId || modalClasses.length === 0}
              className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-ring disabled:opacity-50"
              {...registerEnrolment('academic_class')}
            >
              <option value="">-- Choose Class Offering --</option>
              {modalClasses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.class_grade_name}
                </option>
              ))}
            </AppSelect>
            {enrolErrors.academic_class && (
              <p className="mt-1 text-xs text-destructive">{enrolErrors.academic_class.message}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Section Cohort *</label>
            <AppSelect
              disabled={!modalClassId || modalSections.length === 0}
              className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-ring disabled:opacity-50"
              {...registerEnrolment('section')}
            >
              <option value="">-- Choose Section --</option>
              {modalSections.map((s) => (
                <option key={s.id} value={s.id}>
                  Section {s.name}
                </option>
              ))}
            </AppSelect>
            {enrolErrors.section && (
              <p className="mt-1 text-xs text-destructive">{enrolErrors.section.message}</p>
            )}
          </div>

          <div className="text-xs text-muted-foreground bg-muted/50 p-2.5 rounded-lg border border-border">
            <span className="font-semibold text-foreground">Notice:</span> Roll numbers are assigned sequentially via the &quot;Assign Roll Numbers&quot; bulk action.
          </div>

          <div className="pt-4 flex justify-end space-x-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setIsEnrolModalOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" disabled={isSubmittingEnrolment}>
              Save Enrolment
            </Button>
          </div>
        </form>
      </Modal>

      {/* =================================================================== */}
      {/* MODAL 2: UPLOAD DOCUMENT                                            */}
      {/* =================================================================== */}
      <Modal
        isOpen={isDocModalOpen}
        onClose={() => setIsDocModalOpen(false)}
        title={`Upload Document for ${student.full_name}`}
      >
        <form onSubmit={handleUploadDocumentSubmit} className="space-y-4">
          {docError && <Alert variant="danger">{docError}</Alert>}

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Document Type *</label>
            <AppSelect
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-ring"
            >
              <option value="BIRTH_CERTIFICATE">Birth Certificate</option>
              <option value="TRANSFER_CERTIFICATE">Transfer Certificate</option>
              <option value="PREVIOUS_MARKSHEET">Previous Marksheet / Report Card</option>
              <option value="ADDRESS_PROOF">Address Proof</option>
              <option value="ID_PROOF">Government ID Proof</option>
              <option value="MEDICAL_RECORD">Medical Record</option>
              <option value="OTHER">Other Document</option>
            </AppSelect>
          </div>

          <Input
            label="Document Title *"
            placeholder="e.g. Official Birth Certificate Scan"
            value={docTitle}
            onChange={(e) => setDocTitle(e.target.value)}
            required
          />

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">
              Select File * (.pdf, .jpg, .png, .webp, .doc, .docx - Max 5MB)
            </label>
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.png,.webp,.doc,.docx"
              onChange={(e) => setDocFile(e.target.files?.[0] || null)}
              className="w-full text-sm text-muted-foreground file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-primary/10 file:text-primary hover:file:bg-primary/15"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">
              Description (Optional)
            </label>
            <textarea
              rows={2}
              value={docDescription}
              onChange={(e) => setDocDescription(e.target.value)}
              placeholder="Any relevant notes about the document..."
              className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-ring"
            />
          </div>

          <div className="pt-4 flex justify-end space-x-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setIsDocModalOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Upload Document
            </Button>
          </div>
        </form>
      </Modal>

      {/* =================================================================== */}
      {/* MODAL 3: GENERATE CERTIFICATE                                       */}
      {/* =================================================================== */}
      <Modal
        isOpen={isCertModalOpen}
        onClose={() => setIsCertModalOpen(false)}
        title={`Generate Official Certificate for ${student.full_name}`}
      >
        <div className="space-y-4">
          {certError && <Alert variant="danger">{certError}</Alert>}

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">
              Certificate Classification *
            </label>
            <AppSelect
              value={certType}
              onChange={(e) => {
                setCertType(e.target.value)
                setCertPreview(null)
              }}
              className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-ring"
            >
              <option value="TRANSFER_CERTIFICATE">Transfer Certificate</option>
              <option value="BONAFIDE_CERTIFICATE">Bonafide Student Certificate</option>
              <option value="CONDUCT_CERTIFICATE">Character &amp; Conduct Certificate</option>
            </AppSelect>
          </div>

          {/* Dynamic Additional Fields based on Certificate Type */}
          {certType === 'TRANSFER_CERTIFICATE' && (
            <div className="space-y-3 p-3.5 bg-muted/50 border border-border rounded-xl">
              <span className="text-xs font-semibold text-foreground uppercase tracking-wider block">
                Transfer Details
              </span>
              <div>
                <label className="block text-xs font-medium text-muted-foreground mb-0.5">Reason for Leaving</label>
                <input
                  type="text"
                  value={certReason}
                  onChange={(e) => setCertReason(e.target.value)}
                  placeholder="e.g. Relocating with family"
                  className="w-full px-3 py-1.5 text-xs rounded-lg border border-border bg-background"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-0.5">Date of Leaving</label>
                  <input
                    type="date"
                    value={certLeavingDate}
                    onChange={(e) => setCertLeavingDate(e.target.value)}
                    className="w-full px-3 py-1.5 text-xs rounded-lg border border-border bg-background"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-0.5">Dues Status</label>
                  <input
                    type="text"
                    value={certDues}
                    onChange={(e) => setCertDues(e.target.value)}
                    className="w-full px-3 py-1.5 text-xs rounded-lg border border-border bg-background"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-muted-foreground mb-0.5">General Conduct &amp; Character</label>
                <input
                  type="text"
                  value={certConduct}
                  onChange={(e) => setCertConduct(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs rounded-lg border border-border bg-background"
                />
              </div>
            </div>
          )}

          {certType === 'CONDUCT_CERTIFICATE' && (
            <div className="space-y-3 p-3.5 bg-muted/50 border border-border rounded-xl">
              <span className="text-xs font-semibold text-foreground uppercase tracking-wider block">
                Conduct &amp; Character Assessment
              </span>
              <div>
                <label className="block text-xs font-medium text-muted-foreground mb-0.5">Conduct Assessment</label>
                <input
                  type="text"
                  value={certConduct}
                  onChange={(e) => setCertConduct(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs rounded-lg border border-border bg-background"
                />
              </div>
            </div>
          )}

          {/* Preview Section */}
          {certPreview && (
            <div className="p-4 bg-amber-50/20 border border-amber-200 rounded-xl space-y-3 font-serif">
              <div className="text-center">
                <span className="text-xs font-bold text-muted-foreground uppercase tracking-wide">
                  {certPreview.heading}
                </span>
                {certPreview.subheading && (
                  <p className="text-xs text-muted-foreground italic">{certPreview.subheading}</p>
                )}
              </div>
              <p className="text-xs text-foreground leading-relaxed whitespace-pre-line text-justify">
                {certPreview.body_content}
              </p>
              <div className="flex justify-between items-end pt-2 text-xs text-muted-foreground border-t border-amber-100">
                <span>Issue Date: {certPreview.issue_date}</span>
                <span className="font-semibold">{certPreview.signature_title}</span>
              </div>
            </div>
          )}

          <div className="pt-3 flex items-center justify-between border-t border-border">
            <button
              type="button"
              onClick={() => previewCertMutation.mutate()}
              disabled={previewCertMutation.isPending}
              className="px-3.5 py-2 text-xs font-semibold text-foreground border border-border rounded-lg hover:bg-muted/50 cursor-pointer disabled:opacity-50"
            >
              {previewCertMutation.isPending ? 'Generating Preview...' : 'Preview Certificate'}
            </button>

            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="secondary"
                onClick={() => setIsCertModalOpen(false)}
              >
                Cancel
              </Button>
              <Button
                type="button"
                variant="primary"
                onClick={() => generateCertMutation.mutate()}
                disabled={generateCertMutation.isPending}
              >
                {generateCertMutation.isPending ? 'Generating PDF...' : 'Confirm & Generate PDF'}
              </Button>
            </div>
          </div>
        </div>
      </Modal>
    </div>
  )
}

export default StudentDetailPage
