import React, { useState, useEffect, useCallback } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { admissionsApi } from '../api/admissionsApi'
import showToast from '@/utils/toast'
import Badge from '@/components/ui/AppBadge'
import Modal from '@/components/ui/AppModal'
import ApplicationFormModal from '../components/ApplicationFormModal'
import AdmissionConfirmModal from '../components/AdmissionConfirmModal'

import AppSelect from '@/components/ui/AppSelect'
function getStatusBadgeVariant(status) {
  switch (status) {
    case 'DRAFT':
      return 'default'
    case 'SUBMITTED':
      return 'primary'
    case 'UNDER_REVIEW':
    case 'DOCUMENTS_PENDING':
      return 'warning'
    case 'VERIFIED':
    case 'ACCEPTED':
      return 'primary'
    case 'ADMITTED':
      return 'success'
    case 'REJECTED':
      return 'danger'
    case 'WAITLISTED':
    case 'WITHDRAWN':
      return 'warning'
    default:
      return 'default'
  }
}

export function ApplicationDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()

  const [application, setApplication] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('overview')

  // Modals & Action States
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [isConfirmModalOpen, setIsConfirmModalOpen] = useState(false)

  // Rejection modal
  const [isRejectModalOpen, setIsRejectModalOpen] = useState(false)
  const [rejectionReason, setRejectionReason] = useState('')
  const [rejecting, setRejecting] = useState(false)

  // Document upload state
  const [uploadDocType, setUploadDocType] = useState('BIRTH_CERTIFICATE')
  const [uploadDocTitle, setUploadDocTitle] = useState('')
  const [uploadDocFile, setUploadDocFile] = useState(null)
  const [uploadingDoc, setUploadingDoc] = useState(false)

  // Document verification modal
  const [verifyDocTarget, setVerifyDocTarget] = useState(null)
  const [verifyStatus, setVerifyStatus] = useState('VERIFIED')
  const [verifyRemarks, setVerifyRemarks] = useState('')
  const [verifyingDoc, setVerifyingDoc] = useState(false)

  // Assessment scheduling modal
  const [isAssessmentModalOpen, setIsAssessmentModalOpen] = useState(false)
  const [assessmentForm, setAssessmentForm] = useState({
    assessment_type: 'ENTRANCE_TEST',
    title: '',
    scheduled_date: new Date().toISOString().slice(0, 10),
    scheduled_time: '10:00',
    max_marks: '50',
    conducted_by: '',
    remarks: '',
  })
  const [schedulingAssessment, setSchedulingAssessment] = useState(false)

  // Assessment outcome modal
  const [evaluatingAssessment, setEvaluatingAssessment] = useState(null)
  const [evalOutcome, setEvalOutcome] = useState('PASSED')
  const [evalMarks, setEvalMarks] = useState('')
  const [evalQualitative, setEvalQualitative] = useState('')
  const [evalRemarks, setEvalRemarks] = useState('')
  const [savingOutcome, setSavingOutcome] = useState(false)

  // Student invitation state
  const [invitationData, setInvitationData] = useState(null)
  const [managingInvite, setManagingInvite] = useState(false)
  const [copiedInvite, setCopiedInvite] = useState(false)

  const fetchApplication = useCallback(async () => {
    setLoading(true)
    try {
      const data = await admissionsApi.getApplicationById(id)
      setApplication(data)

      // If student is created, fetch student invitation
      if (data.student) {
        try {
          const inv = await admissionsApi.getStudentInvitation(data.student)
          setInvitationData(inv)
        } catch (e) {
          console.error('Failed to load student invitation:', e)
        }
      }
    } catch (err) {
      console.error('Failed to load application:', err)
      showToast.error('Application not found.')
      navigate('/admissions/applications')
    } finally {
      setLoading(false)
    }
  }, [id, navigate])

  useEffect(() => {
    fetchApplication()
  }, [fetchApplication])

  const handleSubmitApplication = async () => {
    if (!window.confirm('Submit this draft application for verification and review?')) return
    try {
      await admissionsApi.submitApplication(application.id)
      showToast.success('Application submitted for review.')
      fetchApplication()
    } catch (err) {
      console.error('Submit failed:', err)
      showToast.error('Failed to submit application.')
    }
  }

  const handleReviewStatus = async (targetStatus) => {
    try {
      await admissionsApi.reviewApplication(application.id, { status: targetStatus })
      showToast.success('Review status updated.')
      fetchApplication()
    } catch (err) {
      console.error('Review failed:', err)
      showToast.error('Failed to update review status.')
    }
  }

  const handleDecision = async (decision) => {
    if (decision === 'REJECTED') {
      setIsRejectModalOpen(true)
      return
    }

    if (!window.confirm(`Set application decision to ${decision}?`)) return
    try {
      await admissionsApi.decideApplication(application.id, { decision })
      showToast.success(`Application marked as ${decision}.`)
      fetchApplication()
    } catch (err) {
      console.error('Decision failed:', err)
      showToast.error('Failed to record decision.')
    }
  }

  const handleConfirmReject = async (e) => {
    e.preventDefault()
    if (!rejectionReason.trim()) {
      showToast.error('Please specify a rejection reason.')
      return
    }
    setRejecting(true)
    try {
      await admissionsApi.decideApplication(application.id, {
        decision: 'REJECTED',
        rejection_reason: rejectionReason.trim(),
      })
      setIsRejectModalOpen(false)
      showToast.success('Application rejected.')
      fetchApplication()
    } catch (err) {
      console.error('Reject failed:', err)
      showToast.error('Failed to reject application.')
    } finally {
      setRejecting(false)
    }
  }

  const handleUploadDocument = async (e) => {
    e.preventDefault()
    if (!uploadDocFile) {
      showToast.error('Please select a file to upload.')
      return
    }
    setUploadingDoc(true)
    try {
      const formData = new FormData()
      formData.append('file', uploadDocFile)
      formData.append('document_type', uploadDocType)
      formData.append('title', uploadDocTitle.trim() || uploadDocFile.name)

      await admissionsApi.uploadDocument(application.id, formData)
      setUploadDocFile(null)
      setUploadDocTitle('')
      showToast.success('Document uploaded successfully.')
      fetchApplication()
    } catch (err) {
      console.error('Upload failed:', err)
      showToast.error(err.response?.data?.file || 'Failed to upload document.')
    } finally {
      setUploadingDoc(false)
    }
  }

  const handleVerifyDocument = async (e) => {
    e.preventDefault()
    setVerifyingDoc(true)
    try {
      await admissionsApi.verifyDocument(verifyDocTarget.id, {
        verification_status: verifyStatus,
        verification_remarks: verifyRemarks.trim(),
      })
      setVerifyDocTarget(null)
      showToast.success('Document verification updated.')
      fetchApplication()
    } catch (err) {
      console.error('Verify failed:', err)
      showToast.error('Failed to verify document.')
    } finally {
      setVerifyingDoc(false)
    }
  }

  const handleScheduleAssessment = async (e) => {
    e.preventDefault()
    setSchedulingAssessment(true)
    try {
      await admissionsApi.scheduleAssessment(application.id, assessmentForm)
      setIsAssessmentModalOpen(false)
      showToast.success('Assessment scheduled successfully.')
      fetchApplication()
    } catch (err) {
      console.error('Schedule failed:', err)
      showToast.error('Failed to schedule assessment.')
    } finally {
      setSchedulingAssessment(false)
    }
  }

  const handleRecordAssessmentOutcome = async (e) => {
    e.preventDefault()
    setSavingOutcome(true)
    try {
      await admissionsApi.updateAssessment(evaluatingAssessment.id, {
        outcome: evalOutcome,
        marks_obtained: evalMarks || null,
        qualitative_result: evalQualitative.trim(),
        remarks: evalRemarks.trim(),
      })
      setEvaluatingAssessment(null)
      showToast.success('Assessment outcome recorded.')
      fetchApplication()
    } catch (err) {
      console.error('Outcome recording failed:', err)
      showToast.error('Failed to record assessment outcome.')
    } finally {
      setSavingOutcome(false)
    }
  }

  const handleInvitationAction = async (action) => {
    if (!application?.student) return
    setManagingInvite(true)
    try {
      const res = await admissionsApi.generateStudentInvitation(application.student, action)
      setInvitationData(res.invitation ? res : res)
      if (res.raw_token) {
        showToast.success('New student invitation link generated.')
      } else {
        showToast.success('Invitation updated successfully.')
      }
      fetchApplication()
    } catch (err) {
      console.error('Invitation action failed:', err)
      showToast.error('Failed to execute invitation action.')
    } finally {
      setManagingInvite(false)
    }
  }

  if (loading || !application) {
    return <div className="p-12 text-center text-sm text-muted-foreground">Loading applicant dossier...</div>
  }

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Top Breadcrumb & Action Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
            <Link to="/admissions/applications" className="hover:text-primary transition">
              ← Back to Applications
            </Link>
            <span>/</span>
            <span className="font-mono text-primary">{application.application_number}</span>
          </div>

          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              {application.applicant_full_name}
            </h1>
            <Badge variant={getStatusBadgeVariant(application.status)}>
              {application.status_display || application.status}
            </Badge>
            {application.capacity_overridden && (
              <span className="text-[11px] font-semibold text-amber-800 bg-amber-100 px-2 py-0.5 rounded border border-amber-300">
                Capacity Overridden
              </span>
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-0.5">
            Targeting <strong>{application.requested_class_name}</strong> in {application.academic_year_name} (Category: {application.category_display})
          </p>
        </div>

        {/* Dynamic Action Trigger Bar */}
        <div className="flex flex-wrap items-center gap-2">
          {application.status === 'DRAFT' && (
            <>
              <button
                type="button"
                onClick={() => setIsEditModalOpen(true)}
                className="px-3 py-1.5 text-xs font-medium border border-border bg-background text-foreground rounded-lg hover:bg-muted/50 shadow-2xs transition cursor-pointer"
              >
                Edit Form
              </button>
              <button
                type="button"
                onClick={handleSubmitApplication}
                className="px-3.5 py-1.5 text-xs font-semibold bg-primary text-white rounded-lg hover:bg-primary/90 shadow-xs transition cursor-pointer"
              >
                Submit Application
              </button>
            </>
          )}

          {application.status === 'SUBMITTED' && (
            <button
              type="button"
              onClick={() => handleReviewStatus('UNDER_REVIEW')}
              className="px-3.5 py-1.5 text-xs font-semibold bg-amber-600 text-white rounded-lg hover:bg-amber-700 shadow-xs transition cursor-pointer"
            >
              Start Review
            </button>
          )}

          {['SUBMITTED', 'UNDER_REVIEW', 'DOCUMENTS_PENDING', 'VERIFIED', 'WAITLISTED'].includes(application.status) && (
            <>
              <button
                type="button"
                onClick={() => handleDecision('ACCEPTED')}
                className="px-3.5 py-1.5 text-xs font-semibold bg-primary text-white rounded-lg hover:bg-emerald-700 shadow-xs transition cursor-pointer"
              >
                Accept Application
              </button>
              <button
                type="button"
                onClick={() => handleDecision('WAITLISTED')}
                className="px-3 py-1.5 text-xs font-medium border border-amber-300 bg-amber-50 text-amber-800 rounded-lg hover:bg-amber-100 transition cursor-pointer"
              >
                Waitlist
              </button>
              <button
                type="button"
                onClick={() => handleDecision('REJECTED')}
                className="px-3 py-1.5 text-xs font-medium border border-rose-300 bg-rose-50 text-rose-800 rounded-lg hover:bg-rose-100 transition cursor-pointer"
              >
                Reject
              </button>
            </>
          )}

          {(application.status === 'ACCEPTED' || application.status === 'WAITLISTED') && (
            <button
              type="button"
              onClick={() => setIsConfirmModalOpen(true)}
              className="px-4 py-2 text-xs font-bold bg-primary text-white rounded-lg hover:bg-emerald-700 shadow-sm transition cursor-pointer"
            >
              ✓ Confirm Admission & Enrol
            </button>
          )}

          {application.status === 'ADMITTED' && application.student && (
            <Link
              to={`/students/${application.student}`}
              className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-lg hover:bg-primary/90 shadow-xs transition cursor-pointer"
            >
              View Student Dossier ({application.student_admission_number})
            </Link>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-border flex gap-4 text-sm font-medium">
        <button
          type="button"
          onClick={() => setActiveTab('overview')}
          className={`pb-2.5 transition cursor-pointer ${
            activeTab === 'overview'
              ? 'border-b-2 border-primary text-primary font-semibold'
              : 'text-muted-foreground hover:text-foreground'
          }`}
        >
          Overview & Demographics
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('documents')}
          className={`pb-2.5 transition cursor-pointer flex items-center gap-1.5 ${
            activeTab === 'documents'
              ? 'border-b-2 border-primary text-primary font-semibold'
              : 'text-muted-foreground hover:text-foreground'
          }`}
        >
          <span>Supporting Documents</span>
          <span className="px-1.5 py-0.5 rounded-full text-[10px] bg-muted text-foreground">
            {application.documents?.length || 0}
          </span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('assessments')}
          className={`pb-2.5 transition cursor-pointer flex items-center gap-1.5 ${
            activeTab === 'assessments'
              ? 'border-b-2 border-primary text-primary font-semibold'
              : 'text-muted-foreground hover:text-foreground'
          }`}
        >
          <span>Assessments & Interviews</span>
          <span className="px-1.5 py-0.5 rounded-full text-[10px] bg-muted text-foreground">
            {application.assessments?.length || 0}
          </span>
        </button>
        {application.status === 'ADMITTED' && (
          <button
            type="button"
            onClick={() => setActiveTab('invitation')}
            className={`pb-2.5 transition cursor-pointer ${
              activeTab === 'invitation'
                ? 'border-b-2 border-primary text-primary font-semibold'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            Portal Onboarding Invitation
          </button>
        )}
      </div>

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Demographic Card */}
          <div className="bg-background rounded-xl border border-border p-5 shadow-xs space-y-4">
            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider border-b border-border pb-2">
              Applicant Personal Identity
            </h3>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <span className="text-muted-foreground block">Full Name:</span>
                <span className="font-semibold text-foreground">{application.applicant_full_name}</span>
              </div>
              <div>
                <span className="text-muted-foreground block">Date of Birth:</span>
                <span className="font-semibold text-foreground">{application.date_of_birth}</span>
              </div>
              <div>
                <span className="text-muted-foreground block">Gender:</span>
                <span className="font-semibold text-foreground">{application.gender_display || application.gender}</span>
              </div>
              <div>
                <span className="text-muted-foreground block">Blood Group:</span>
                <span className="font-semibold text-foreground">{application.blood_group}</span>
              </div>
              <div>
                <span className="text-muted-foreground block">Email:</span>
                <span className="font-semibold text-foreground">{application.email || '—'}</span>
              </div>
              <div>
                <span className="text-muted-foreground block">Contact Phone:</span>
                <span className="font-semibold text-foreground">{application.mobile_number || '—'}</span>
              </div>
              <div className="col-span-2">
                <span className="text-muted-foreground block">Residential Address:</span>
                <span className="text-foreground">
                  {[application.address_line1, application.address_line2, application.city, application.state, application.postal_code].filter(Boolean).join(', ') || '—'}
                </span>
              </div>
            </div>

            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider border-b border-border pb-2 pt-3">
              Previous Schooling
            </h3>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <span className="text-muted-foreground block">Previous School:</span>
                <span className="font-semibold text-foreground">{application.previous_school || '—'}</span>
              </div>
              <div>
                <span className="text-muted-foreground block">Last Completed Class:</span>
                <span className="font-semibold text-foreground">{application.previous_class || '—'}</span>
              </div>
            </div>
          </div>

          {/* Guardian & Internal Remarks Card */}
          <div className="space-y-6">
            <div className="bg-background rounded-xl border border-border p-5 shadow-xs space-y-4">
              <h3 className="text-xs font-bold text-foreground uppercase tracking-wider border-b border-border pb-2">
                Parent & Guardian Contacts
              </h3>
              <div className="space-y-3 text-xs">
                <div className="bg-muted/50 p-3 rounded-lg border border-border">
                  <div className="font-bold text-foreground text-sm">{application.primary_guardian_name}</div>
                  <div className="text-muted-foreground capitalize">{application.primary_guardian_relation} (Primary Guardian)</div>
                  <div className="mt-2 text-foreground">Phone: <strong>{application.primary_guardian_phone}</strong></div>
                  {application.primary_guardian_email && (
                    <div className="text-foreground">Email: {application.primary_guardian_email}</div>
                  )}
                  {application.primary_guardian_occupation && (
                    <div className="text-foreground">Occupation: {application.primary_guardian_occupation}</div>
                  )}
                </div>

                {application.secondary_guardian_name && (
                  <div className="bg-muted/50 p-3 rounded-lg border border-border">
                    <div className="font-bold text-foreground">{application.secondary_guardian_name}</div>
                    <div className="text-muted-foreground capitalize">{application.secondary_guardian_relation || 'Secondary Guardian'}</div>
                    {application.secondary_guardian_phone && (
                      <div className="mt-1 text-foreground">Phone: {application.secondary_guardian_phone}</div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Rejection / Internal remarks */}
            <div className="bg-background rounded-xl border border-border p-5 shadow-xs space-y-2 text-xs">
              {application.rejection_reason && (
                <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-rose-900 mb-3">
                  <strong className="block text-rose-950 uppercase text-[11px] mb-1">Rejection Reason:</strong>
                  {application.rejection_reason}
                </div>
              )}

              <h4 className="font-bold text-foreground uppercase tracking-wider">Administrative Notes</h4>
              <p className="text-muted-foreground whitespace-pre-line bg-muted/50 p-3 rounded-lg border border-border">
                {application.internal_remarks || 'No internal administrative remarks recorded.'}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Documents */}
      {activeTab === 'documents' && (
        <div className="space-y-6">
          {/* Upload Form */}
          <div className="bg-background rounded-xl border border-border p-5 shadow-xs">
            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider mb-3">
              Upload Supporting Document
            </h3>
            <form onSubmit={handleUploadDocument} className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">Document Category</label>
                <AppSelect
                  value={uploadDocType}
                  onChange={(e) => setUploadDocType(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs bg-muted/50 border border-border rounded-lg"
                >
                  <option value="BIRTH_CERTIFICATE">Birth Certificate</option>
                  <option value="PREVIOUS_MARKSHEET">Previous Marksheet / Report Card</option>
                  <option value="TRANSFER_CERTIFICATE">Transfer Certificate (TC)</option>
                  <option value="ADDRESS_PROOF">Address Proof</option>
                  <option value="PHOTO">Applicant Photograph</option>
                  <option value="AADHAAR">Aadhaar / National ID</option>
                  <option value="OTHER">Other Supporting Document</option>
                </AppSelect>
              </div>

              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">Title / Description</label>
                <input
                  type="text"
                  value={uploadDocTitle}
                  onChange={(e) => setUploadDocTitle(e.target.value)}
                  placeholder="e.g. Birth Certificate Original"
                  className="w-full px-3 py-1.5 text-xs bg-muted/50 border border-border rounded-lg"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">File (PDF, PNG, JPG, max 5MB)</label>
                <input
                  type="file"
                  required
                  onChange={(e) => setUploadDocFile(e.target.files[0])}
                  className="w-full text-xs text-muted-foreground file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-primary/10 file:text-primary hover:file:bg-primary/15"
                />
              </div>

              <div>
                <button
                  type="submit"
                  disabled={uploadingDoc}
                  className="w-full py-1.5 text-xs font-semibold bg-primary text-white rounded-lg hover:bg-primary/90 transition cursor-pointer shadow-xs disabled:opacity-50"
                >
                  {uploadingDoc ? 'Uploading...' : '+ Upload Document'}
                </button>
              </div>
            </form>
          </div>

          {/* Document List */}
          <div className="bg-background rounded-xl border border-border overflow-hidden shadow-xs">
            <div className="p-4 border-b border-border font-semibold text-foreground text-sm">
              Uploaded Documents ({application.documents?.length || 0})
            </div>
            {application.documents?.length === 0 ? (
              <div className="p-8 text-center text-sm text-muted-foreground">
                No documents uploaded yet for this application.
              </div>
            ) : (
              <div className="divide-y divide-slate-200">
                {application.documents.map((doc) => (
                  <div key={doc.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-foreground text-sm">{doc.title}</span>
                        <span className="px-2 py-0.5 rounded bg-muted text-foreground text-[10px] border border-border">
                          {doc.document_type_display}
                        </span>
                        <Badge
                          variant={
                            doc.verification_status === 'VERIFIED'
                              ? 'success'
                              : doc.verification_status === 'REJECTED'
                              ? 'danger'
                              : 'warning'
                          }
                        >
                          {doc.verification_status_display}
                        </Badge>
                      </div>
                      <div className="text-muted-foreground text-[11px] mt-1">
                        Size: {(doc.file_size / 1024).toFixed(1)} KB • Uploaded:{' '}
                        {new Date(doc.created_at).toLocaleDateString()}
                        {doc.verified_by_name && ` • Verified by: ${doc.verified_by_name}`}
                      </div>
                      {doc.verification_remarks && (
                        <div className="mt-1 text-muted-foreground italic">
                          Remarks: {doc.verification_remarks}
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-2">
                      <a
                        href={`/api/v1/admissions/documents/${doc.id}/download/`}
                        target="_blank"
                        rel="noreferrer"
                        className="px-3 py-1 bg-muted text-foreground rounded border border-border hover:bg-muted font-medium"
                      >
                        Download / View
                      </a>
                      <button
                        type="button"
                        onClick={() => {
                          setVerifyDocTarget(doc)
                          setVerifyStatus('VERIFIED')
                          setVerifyRemarks('')
                        }}
                        className="px-3 py-1 bg-primary/10 text-primary rounded border border-emerald-300 hover:bg-primary/15 font-medium"
                      >
                        Verify / Reject
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Assessments */}
      {activeTab === 'assessments' && (
        <div className="space-y-6">
          <div className="flex justify-between items-center bg-background p-4 rounded-xl border border-border shadow-xs">
            <div>
              <h3 className="font-bold text-foreground text-sm">Entrance Tests & Interviews</h3>
              <p className="text-xs text-muted-foreground">Optional assessments scheduled for this applicant.</p>
            </div>
            <button
              type="button"
              onClick={() => setIsAssessmentModalOpen(true)}
              className="px-3.5 py-1.5 text-xs font-semibold bg-primary text-white rounded-lg hover:bg-primary/90 shadow-xs cursor-pointer"
            >
              + Schedule Assessment
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {application.assessments?.length === 0 ? (
              <div className="col-span-2 p-12 text-center text-sm text-muted-foreground bg-background rounded-xl border border-border">
                No entrance evaluations or interviews scheduled.
              </div>
            ) : (
              application.assessments.map((asmt) => (
                <div key={asmt.id} className="bg-background rounded-xl border border-border p-4 shadow-xs space-y-3 text-xs">
                  <div className="flex items-start justify-between">
                    <div>
                      <h4 className="font-bold text-foreground text-sm">{asmt.title}</h4>
                      <span className="text-muted-foreground">{asmt.assessment_type_display}</span>
                    </div>
                    <Badge
                      variant={
                        asmt.outcome === 'PASSED' || asmt.outcome === 'RECOMMENDED'
                          ? 'success'
                          : asmt.outcome === 'FAILED' || asmt.outcome === 'NOT_RECOMMENDED'
                          ? 'danger'
                          : 'default'
                      }
                    >
                      {asmt.outcome_display}
                    </Badge>
                  </div>

                  <div className="grid grid-cols-2 gap-2 text-foreground bg-muted/50 p-2.5 rounded-lg border border-border">
                    <div>
                      <span className="text-muted-foreground block text-[11px]">Scheduled Date:</span>
                      <strong>{asmt.scheduled_date} {asmt.scheduled_time || ''}</strong>
                    </div>
                    <div>
                      <span className="text-muted-foreground block text-[11px]">Score / Marks:</span>
                      <strong>
                        {asmt.marks_obtained !== null ? `${asmt.marks_obtained} / ${asmt.max_marks || 'N/A'}` : 'Not Graded'}
                      </strong>
                    </div>
                    {asmt.conducted_by && (
                      <div className="col-span-2">
                        <span className="text-muted-foreground block text-[11px]">Examiner / Interviewer:</span>
                        <span>{asmt.conducted_by}</span>
                      </div>
                    )}
                    {asmt.qualitative_result && (
                      <div className="col-span-2">
                        <span className="text-muted-foreground block text-[11px]">Qualitative Summary:</span>
                        <span>{asmt.qualitative_result}</span>
                      </div>
                    )}
                  </div>

                  {asmt.remarks && (
                    <p className="text-muted-foreground italic bg-background p-2 border border-border rounded">
                      Feedback: {asmt.remarks}
                    </p>
                  )}

                  <div className="pt-2 flex justify-end">
                    <button
                      type="button"
                      onClick={() => {
                        setEvaluatingAssessment(asmt)
                        setEvalOutcome(asmt.outcome || 'PASSED')
                        setEvalMarks(asmt.marks_obtained || '')
                        setEvalQualitative(asmt.qualitative_result || '')
                        setEvalRemarks(asmt.remarks || '')
                      }}
                      className="px-3 py-1 bg-primary/10 text-primary rounded border border-primary/30 hover:bg-primary/15 font-semibold"
                    >
                      Record / Update Outcome
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Tab 4: Student Portal Invitation */}
      {activeTab === 'invitation' && application.status === 'ADMITTED' && (
        <div className="bg-background rounded-xl border border-border p-6 shadow-xs space-y-6 max-w-2xl">
          <div>
            <h3 className="font-bold text-foreground text-base">Student Portal Onboarding Invitation</h3>
            <p className="text-xs text-muted-foreground mt-1">
              Issue or manage secure single-use access links for the student to establish their portal account.
            </p>
          </div>

          <div className="bg-muted/50 p-4 rounded-xl border border-border space-y-3 text-xs">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-muted-foreground block">Invitation Status:</span>
                <strong className="text-foreground capitalize">
                  {invitationData?.status || 'No invitation issued yet'}
                </strong>
              </div>
              {invitationData?.expires_at && (
                <div>
                  <span className="text-muted-foreground block">Expires:</span>
                  <strong>{new Date(invitationData.expires_at).toLocaleString()}</strong>
                </div>
              )}
            </div>

            {invitationData?.raw_token && (
              <div className="pt-2 space-y-1">
                <span className="font-semibold text-foreground">Active Invitation Link:</span>
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    readOnly
                    value={`${window.location.origin}/student-invite/${invitationData.raw_token}`}
                    className="w-full px-2.5 py-1 text-xs bg-background border border-border rounded font-mono"
                  />
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard.writeText(`${window.location.origin}/student-invite/${invitationData.raw_token}`)
                      setCopiedInvite(true)
                      setTimeout(() => setCopiedInvite(false), 3000)
                    }}
                    className="px-3 py-1 bg-primary text-white rounded font-medium hover:bg-primary/90 whitespace-nowrap"
                  >
                    {copiedInvite ? 'Copied!' : 'Copy'}
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center gap-3 pt-2">
            <button
              type="button"
              disabled={managingInvite}
              onClick={() => handleInvitationAction('generate')}
              className="px-3.5 py-2 text-xs font-semibold bg-primary text-white rounded-lg hover:bg-primary/90 transition cursor-pointer disabled:opacity-50"
            >
              Generate New Invitation
            </button>
            <button
              type="button"
              disabled={managingInvite}
              onClick={() => handleInvitationAction('regenerate')}
              className="px-3.5 py-2 text-xs font-medium border border-border bg-background text-foreground rounded-lg hover:bg-muted/50 transition cursor-pointer disabled:opacity-50"
            >
              Regenerate Link
            </button>
            <button
              type="button"
              disabled={managingInvite}
              onClick={() => handleInvitationAction('revoke')}
              className="px-3.5 py-2 text-xs font-medium border border-rose-300 bg-rose-50 text-rose-700 rounded-lg hover:bg-rose-100 transition cursor-pointer disabled:opacity-50"
            >
              Revoke Pending
            </button>
          </div>
        </div>
      )}

      {/* Reject Modal */}
      <Modal isOpen={isRejectModalOpen} onClose={() => setIsRejectModalOpen(false)} title="Reject Application" maxWidth="max-w-md">
        <form onSubmit={handleConfirmReject} className="space-y-4">
          <p className="text-xs text-muted-foreground">
            Please specify the formal reason for rejecting this admission application. This will be permanently recorded in the audit trail.
          </p>
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Rejection Reason *
            </label>
            <textarea
              rows={3}
              required
              value={rejectionReason}
              onChange={(e) => setRejectionReason(e.target.value)}
              placeholder="e.g. Incomplete eligibility criteria, age mismatch, entrance test score below threshold..."
              className="w-full px-3 py-2 text-xs border border-border rounded-lg focus:ring-2 focus:ring-rose-500 focus:outline-hidden"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setIsRejectModalOpen(false)}
              className="px-3 py-1.5 text-xs border border-border rounded-lg hover:bg-muted/50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={rejecting}
              className="px-3.5 py-1.5 text-xs font-semibold bg-rose-600 text-white rounded-lg hover:bg-rose-700 disabled:opacity-50"
            >
              {rejecting ? 'Rejecting...' : 'Confirm Rejection'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Document Verify Modal */}
      {verifyDocTarget && (
        <Modal isOpen={Boolean(verifyDocTarget)} onClose={() => setVerifyDocTarget(null)} title={`Verify: ${verifyDocTarget.title}`} maxWidth="max-w-md">
          <form onSubmit={handleVerifyDocument} className="space-y-4 text-xs">
            <div>
              <label className="block font-semibold text-foreground mb-1">Verification Status *</label>
              <AppSelect
                value={verifyStatus}
                onChange={(e) => setVerifyStatus(e.target.value)}
                className="w-full px-3 py-1.5 border border-border rounded-lg"
              >
                <option value="VERIFIED">Verified (Approved)</option>
                <option value="REJECTED">Rejected (Requires Correction)</option>
              </AppSelect>
            </div>
            <div>
              <label className="block font-semibold text-foreground mb-1">Verification Remarks</label>
              <textarea
                rows={2}
                value={verifyRemarks}
                onChange={(e) => setVerifyRemarks(e.target.value)}
                placeholder="Optional notes or rejection explanation..."
                className="w-full px-3 py-1.5 border border-border rounded-lg"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setVerifyDocTarget(null)} className="px-3 py-1.5 border rounded-lg">
                Cancel
              </button>
              <button type="submit" disabled={verifyingDoc} className="px-3.5 py-1.5 bg-primary text-white rounded-lg font-semibold">
                {verifyingDoc ? 'Saving...' : 'Save Verification'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* Assessment Schedule Modal */}
      <Modal isOpen={isAssessmentModalOpen} onClose={() => setIsAssessmentModalOpen(false)} title="Schedule Assessment / Interview" maxWidth="max-w-lg">
        <form onSubmit={handleScheduleAssessment} className="space-y-4 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-foreground mb-1">Assessment Type *</label>
              <AppSelect
                value={assessmentForm.assessment_type}
                onChange={(e) => setAssessmentForm((prev) => ({ ...prev, assessment_type: e.target.value }))}
                className="w-full px-3 py-1.5 border rounded-lg"
              >
                <option value="ENTRANCE_TEST">Entrance Examination</option>
                <option value="INTERVIEW">Interview</option>
                <option value="INTERACTION">Interaction</option>
                <option value="OTHER">Other</option>
              </AppSelect>
            </div>
            <div>
              <label className="block font-semibold text-foreground mb-1">Assessment Title *</label>
              <input
                type="text"
                required
                value={assessmentForm.title}
                onChange={(e) => setAssessmentForm((prev) => ({ ...prev, title: e.target.value }))}
                placeholder="e.g. Class 1 Readiness Test"
                className="w-full px-3 py-1.5 border rounded-lg"
              />
            </div>
            <div>
              <label className="block font-semibold text-foreground mb-1">Date *</label>
              <input
                type="date"
                required
                value={assessmentForm.scheduled_date}
                onChange={(e) => setAssessmentForm((prev) => ({ ...prev, scheduled_date: e.target.value }))}
                className="w-full px-3 py-1.5 border rounded-lg"
              />
            </div>
            <div>
              <label className="block font-semibold text-foreground mb-1">Time</label>
              <input
                type="time"
                value={assessmentForm.scheduled_time}
                onChange={(e) => setAssessmentForm((prev) => ({ ...prev, scheduled_time: e.target.value }))}
                className="w-full px-3 py-1.5 border rounded-lg"
              />
            </div>
            <div>
              <label className="block font-semibold text-foreground mb-1">Max Score</label>
              <input
                type="number"
                value={assessmentForm.max_marks}
                onChange={(e) => setAssessmentForm((prev) => ({ ...prev, max_marks: e.target.value }))}
                className="w-full px-3 py-1.5 border rounded-lg"
              />
            </div>
            <div>
              <label className="block font-semibold text-foreground mb-1">Interviewer / Examiner</label>
              <input
                type="text"
                value={assessmentForm.conducted_by}
                onChange={(e) => setAssessmentForm((prev) => ({ ...prev, conducted_by: e.target.value }))}
                placeholder="e.g. Mrs. Sharma"
                className="w-full px-3 py-1.5 border rounded-lg"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setIsAssessmentModalOpen(false)} className="px-3 py-1.5 border rounded-lg">
              Cancel
            </button>
            <button type="submit" disabled={schedulingAssessment} className="px-3.5 py-1.5 bg-primary text-white rounded-lg font-semibold">
              {schedulingAssessment ? 'Scheduling...' : 'Schedule'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Record Assessment Outcome Modal */}
      {evaluatingAssessment && (
        <Modal isOpen={Boolean(evaluatingAssessment)} onClose={() => setEvaluatingAssessment(null)} title={`Record Outcome: ${evaluatingAssessment.title}`} maxWidth="max-w-md">
          <form onSubmit={handleRecordAssessmentOutcome} className="space-y-4 text-xs">
            <div>
              <label className="block font-semibold text-foreground mb-1">Evaluation Outcome *</label>
              <AppSelect
                value={evalOutcome}
                onChange={(e) => setEvalOutcome(e.target.value)}
                className="w-full px-3 py-1.5 border rounded-lg"
              >
                <option value="PASSED">Passed</option>
                <option value="FAILED">Failed</option>
                <option value="RECOMMENDED">Recommended for Admission</option>
                <option value="NOT_RECOMMENDED">Not Recommended</option>
                <option value="PENDING">Pending Evaluation</option>
              </AppSelect>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-semibold text-foreground mb-1">Score Obtained</label>
                <input
                  type="number"
                  step="0.5"
                  value={evalMarks}
                  onChange={(e) => setEvalMarks(e.target.value)}
                  placeholder={`Max: ${evaluatingAssessment.max_marks || 'N/A'}`}
                  className="w-full px-3 py-1.5 border rounded-lg"
                />
              </div>
              <div>
                <label className="block font-semibold text-foreground mb-1">Qualitative Grade</label>
                <input
                  type="text"
                  value={evalQualitative}
                  onChange={(e) => setEvalQualitative(e.target.value)}
                  placeholder="e.g. Excellent / Good"
                  className="w-full px-3 py-1.5 border rounded-lg"
                />
              </div>
            </div>
            <div>
              <label className="block font-semibold text-foreground mb-1">Examiner Remarks</label>
              <textarea
                rows={2}
                value={evalRemarks}
                onChange={(e) => setEvalRemarks(e.target.value)}
                placeholder="Evaluation notes, strengths, improvement areas..."
                className="w-full px-3 py-1.5 border rounded-lg"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEvaluatingAssessment(null)} className="px-3 py-1.5 border rounded-lg">
                Cancel
              </button>
              <button type="submit" disabled={savingOutcome} className="px-3.5 py-1.5 bg-primary text-white rounded-lg font-semibold">
                {savingOutcome ? 'Saving...' : 'Save Evaluation'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* Edit Application Modal */}
      {isEditModalOpen && (
        <ApplicationFormModal
          isOpen={isEditModalOpen}
          onClose={() => setIsEditModalOpen(false)}
          application={application}
          onSaved={fetchApplication}
        />
      )}

      {/* Confirm Admission Modal */}
      {isConfirmModalOpen && (
        <AdmissionConfirmModal
          isOpen={isConfirmModalOpen}
          onClose={() => setIsConfirmModalOpen(false)}
          application={application}
          onConfirmed={fetchApplication}
        />
      )}
    </div>
  )
}

export default ApplicationDetailPage
