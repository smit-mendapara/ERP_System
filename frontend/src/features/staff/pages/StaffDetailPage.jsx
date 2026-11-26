import { useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import staffApi from '../api/staffApi'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import Alert from '@/components/ui/AppAlert'
import StaffInvitationModal from '../components/StaffInvitationModal'

export default function StaffDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [invitationModalOpen, setInvitationModalOpen] = useState(false)
  const [activeInvitationData, setActiveInvitationData] = useState(null)
  const [actionMessage, setActionMessage] = useState({ type: '', text: '' })

  const { data: staff, isLoading, error } = useQuery({
    queryKey: ['staff-detail', id],
    queryFn: () => staffApi.getStaffMember(id),
  })

  // Teacher assignments for this staff
  const { data: classTeacherAssignments = [] } = useQuery({
    queryKey: ['staff-class-assignments', id],
    queryFn: () => staffApi.getClassTeachers({ teacher: id }),
    enabled: !!staff?.is_teaching,
  })

  const { data: subjectTeacherAssignments = [] } = useQuery({
    queryKey: ['staff-subject-assignments', id],
    queryFn: () => staffApi.getSubjectTeachers({ teacher: id }),
    enabled: !!staff?.is_teaching,
  })

  // Mutations
  const toggleActiveMutation = useMutation({
    mutationFn: (newActive) => {
      if (newActive) return staffApi.activateStaffMember(id)
      return staffApi.deactivateStaffMember(id)
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries(['staff-detail', id])
      setActionMessage({ type: 'success', text: data.message || 'Status updated successfully.' })
      setTimeout(() => setActionMessage({ type: '', text: '' }), 3000)
    },
  })

  const regenerateInvitationMutation = useMutation({
    mutationFn: () => staffApi.generateInvitation(id),
    onSuccess: (data) => {
      queryClient.invalidateQueries(['staff-detail', id])
      setActiveInvitationData(data)
      setInvitationModalOpen(true)
    },
    onError: (err) => {
      setActionMessage({ type: 'danger', text: err.response?.data?.detail || err.message })
    },
  })

  const revokeInvitationMutation = useMutation({
    mutationFn: () => staffApi.revokeInvitation(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['staff-detail', id])
      setActionMessage({ type: 'success', text: 'Pending invitation revoked.' })
      setTimeout(() => setActionMessage({ type: '', text: '' }), 3000)
    },
  })

  if (isLoading) {
    return (
      <div className="py-16 text-center text-muted-foreground">
        Loading staff dossier...
      </div>
    )
  }

  if (error || !staff) {
    return (
      <div className="py-16 text-center space-y-4">
        <h2 className="text-xl font-bold text-foreground">Staff Member Not Found</h2>
        <p className="text-sm text-muted-foreground">The requested staff record does not exist or may have been removed.</p>
        <Button onClick={() => navigate('/staff')}>Back to Directory</Button>
      </div>
    )
  }

  const latestInv = staff.latest_invitation

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Breadcrumb Navigation */}
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <Link to="/" className="hover:text-foreground">Overview</Link>
        <span>/</span>
        <Link to="/staff" className="hover:text-foreground">Staff Management</Link>
        <span>/</span>
        <span className="text-foreground font-semibold">{staff.full_name}</span>
      </div>

      {actionMessage.text && <Alert variant={actionMessage.type}>{actionMessage.text}</Alert>}

      {/* Header Profile Card */}
      <div className="bg-background p-6 rounded-2xl border border-border shadow-xs flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
        <div className="flex items-center gap-4">
          {staff.photo_url ? (
            <img
              src={staff.photo_url}
              alt={staff.full_name}
              className="w-16 h-16 rounded-full object-cover border-2 border-primary/30"
            />
          ) : (
            <div className="w-16 h-16 rounded-full bg-primary/15 text-primary flex items-center justify-center font-bold text-xl border-2 border-primary/30 shrink-0">
              {staff.full_name?.charAt(0) || 'S'}
            </div>
          )}
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-foreground">{staff.full_name}</h1>
              <span className="font-mono text-xs px-2 py-0.5 bg-muted border border-border rounded font-semibold text-foreground">
                {staff.employee_id}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2 mt-1 text-xs text-muted-foreground">
              <span className="font-medium text-foreground">{staff.category_name}</span>
              <span>•</span>
              <span>{staff.designation_name || 'Staff Member'}</span>
              <span>•</span>
              <span>{staff.department_name || 'Institution-wide'}</span>
              <span>•</span>
              {staff.is_active ? <Badge variant="success">Active</Badge> : <Badge variant="danger">Inactive</Badge>}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Link to={`/staff/${id}/edit`}>
            <Button variant="outline" size="sm">
              Edit Profile
            </Button>
          </Link>
          <Button
            variant={staff.is_active ? 'secondary' : 'success'}
            size="sm"
            onClick={() => toggleActiveMutation.mutate(!staff.is_active)}
          >
            {staff.is_active ? 'Deactivate Staff' : 'Activate Staff'}
          </Button>
        </div>
      </div>

      {/* Grid: Details */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Left 2 Cols: Employment & Personal Dossier */}
        <div className="md:col-span-2 space-y-6">
          {/* Employment Details */}
          <div className="bg-background p-6 rounded-xl border border-border shadow-xs space-y-4">
            <h2 className="text-base font-bold text-foreground border-b border-border pb-2">
              Employment Details
            </h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-xs">
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Employee ID</span>
                <p className="font-mono text-sm font-semibold text-foreground mt-0.5">{staff.employee_id}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Staff Category</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.category_name}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Classification</span>
                <p className="mt-0.5">
                  {staff.is_teaching ? <Badge variant="primary">Teaching</Badge> : <Badge variant="neutral">Non-Teaching</Badge>}
                </p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Department</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.department_name || '—'}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Designation</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.designation_name || '—'}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Joining Date</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.joining_date || '—'}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Employment Type</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.employment_type_display || staff.employment_type}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Employment Status</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.employment_status_display || staff.employment_status}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Record Registered</span>
                <p className="text-sm text-muted-foreground mt-0.5">{new Date(staff.created_at).toLocaleDateString()}</p>
              </div>
            </div>

            {(staff.qualification || staff.experience) && (
              <div className="pt-3 border-t border-border grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                {staff.qualification && (
                  <div>
                    <span className="text-muted-foreground uppercase font-semibold">Qualifications</span>
                    <p className="text-sm font-medium text-foreground mt-0.5">{staff.qualification}</p>
                  </div>
                )}
                {staff.experience && (
                  <div>
                    <span className="text-muted-foreground uppercase font-semibold">Experience</span>
                    <p className="text-sm font-medium text-foreground mt-0.5">{staff.experience}</p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Personal & Contact Details */}
          <div className="bg-background p-6 rounded-xl border border-border shadow-xs space-y-4">
            <h2 className="text-base font-bold text-foreground border-b border-border pb-2">
              Personal & Contact Information
            </h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-xs">
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Gender</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.gender_display || staff.gender}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Date of Birth</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.date_of_birth || 'Not Specified'}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase font-semibold">Mobile Number</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.mobile_number}</p>
              </div>
              <div className="sm:col-span-2">
                <span className="text-muted-foreground uppercase font-semibold">Email Address</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.email || '—'}</p>
              </div>
              <div className="col-span-2 sm:col-span-3">
                <span className="text-muted-foreground uppercase font-semibold">Residential Address</span>
                <p className="text-sm font-medium text-foreground mt-0.5">{staff.address || '—'}</p>
              </div>
            </div>

            {(staff.emergency_contact_name || staff.emergency_contact_number) && (
              <div className="pt-3 border-t border-border text-xs">
                <span className="text-muted-foreground uppercase font-semibold">Emergency Contact</span>
                <p className="text-sm font-medium text-foreground mt-0.5">
                  {staff.emergency_contact_name || 'Contact'} ({staff.emergency_contact_number || 'No number'})
                </p>
              </div>
            )}
          </div>

          {/* Teacher Assignments (for teaching staff) */}
          {staff.is_teaching && (
            <div className="bg-background p-6 rounded-xl border border-border shadow-xs space-y-4">
              <div className="flex justify-between items-center border-b border-border pb-2">
                <h2 className="text-base font-bold text-foreground">
                  Teaching & Curriculum Allocations
                </h2>
                <Link to="/staff" className="text-xs text-primary font-semibold hover:underline">
                  Manage Assignments →
                </Link>
              </div>

              {/* Class Teacher */}
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase text-muted-foreground">Class Teacher In-Charge</h3>
                {classTeacherAssignments.length === 0 ? (
                  <p className="text-xs text-muted-foreground">Not assigned as Class Teacher for any section.</p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {classTeacherAssignments.map((cta) => (
                      <span
                        key={cta.id}
                        className="px-3 py-1 bg-primary/10 border border-primary/30 text-primary rounded-lg text-xs font-semibold"
                      >
                        {cta.class_name} - Section {cta.section_name} ({cta.academic_year_name})
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Subject Allocations */}
              <div className="space-y-2 pt-2 border-t border-border">
                <h3 className="text-xs font-semibold uppercase text-muted-foreground">Subject Teaching Allocations</h3>
                {subjectTeacherAssignments.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No subject teaching allocations recorded.</p>
                ) : (
                  <div className="divide-y divide-slate-100 text-xs">
                    {subjectTeacherAssignments.map((sta) => (
                      <div key={sta.id} className="py-2 flex justify-between items-center">
                        <div>
                          <span className="font-semibold text-foreground">{sta.subject_name}</span>{' '}
                          <span className="font-mono text-muted-foreground">({sta.subject_code})</span>
                          <p className="text-[11px] text-muted-foreground mt-0.5">
                            {sta.class_name} • Section {sta.section_name}
                          </p>
                        </div>
                        <span className="text-[11px] font-medium text-muted-foreground">{sta.academic_year_name}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Right 1 Col: Portal Login & Invitation Status */}
        <div className="space-y-6">
          <div className="bg-background p-6 rounded-xl border border-border shadow-xs space-y-4">
            <h2 className="text-base font-bold text-foreground border-b border-border pb-2">
              Login & Portal Access
            </h2>

            {staff.has_account ? (
              <div className="space-y-3">
                <div className="flex items-center gap-2">
                  <Badge variant="success">Account Linked</Badge>
                  <span className="text-xs text-muted-foreground">Active User</span>
                </div>
                <div className="bg-muted/50 p-3 rounded-lg border border-border space-y-2 text-xs">
                  <div>
                    <span className="text-muted-foreground">Username:</span>
                    <p className="font-semibold font-mono text-foreground">{staff.user_details?.username}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Assigned Roles:</span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {staff.user_details?.roles?.map((r) => (
                        <span key={r} className="px-2 py-0.5 bg-primary/10 border border-primary/30 text-primary rounded text-[11px] font-semibold">
                          {r}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted-foreground font-semibold uppercase">Invitation:</span>
                  {latestInv ? (
                    latestInv.status === 'PENDING' ? (
                      <Badge variant="warning">Pending (24h)</Badge>
                    ) : latestInv.status === 'EXPIRED' ? (
                      <Badge variant="danger">Expired</Badge>
                    ) : latestInv.status === 'REVOKED' ? (
                      <Badge variant="neutral">Revoked</Badge>
                    ) : (
                      <Badge variant="neutral">{latestInv.status}</Badge>
                    )
                  ) : (
                    <Badge variant="neutral">No Token</Badge>
                  )}
                </div>

                {latestInv?.expires_at && (
                  <p className="text-xs text-muted-foreground">
                    Expiry: {new Date(latestInv.expires_at).toLocaleString()}
                  </p>
                )}

                <div className="space-y-2 pt-2 border-t border-border">
                  <Button
                    variant="primary"
                    size="sm"
                    className="w-full"
                    onClick={() => regenerateInvitationMutation.mutate()}
                    disabled={regenerateInvitationMutation.isPending}
                  >
                    {regenerateInvitationMutation.isPending ? 'Issuing...' : 'Generate / Regenerate Link'}
                  </Button>

                  {latestInv?.status === 'PENDING' && (
                    <Button
                      variant="outline"
                      size="sm"
                      className="w-full text-destructive hover:text-destructive"
                      onClick={() => revokeInvitationMutation.mutate()}
                      disabled={revokeInvitationMutation.isPending}
                    >
                      Revoke Pending Link
                    </Button>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Invitation Modal */}
      {activeInvitationData && (
        <StaffInvitationModal
          isOpen={invitationModalOpen}
          onClose={() => setInvitationModalOpen(false)}
          invitation={activeInvitationData}
          staffName={staff.full_name}
          employeeId={staff.employee_id}
          onRegenerate={() => regenerateInvitationMutation.mutate()}
        />
      )}
    </div>
  )
}

