import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import guardiansApi from '../api/guardiansApi'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'
import SingleInvitationModal from '../../../components/ui/SingleInvitationModal'

import AppSelect from '@/components/ui/AppSelect'
const RELATIONSHIP_OPTIONS = [
  { value: 'FATHER', label: 'Father' },
  { value: 'MOTHER', label: 'Mother' },
  { value: 'STEP_FATHER', label: 'Step Father' },
  { value: 'STEP_MOTHER', label: 'Step Mother' },
  { value: 'LEGAL_GUARDIAN', label: 'Legal Guardian' },
  { value: 'GRANDFATHER', label: 'Grandfather' },
  { value: 'GRANDMOTHER', label: 'Grandmother' },
  { value: 'GUARDIAN', label: 'Guardian' },
  { value: 'OTHER', label: 'Other' },
]

export function GuardianDetailPage() {
  const { id } = useParams()
  const { roles } = useAuth()
  const isSchoolAdmin = roles.some((r) => ['School Admin', 'Admin'].includes(r))
  const isPrincipal = roles.includes('Principal')
  const canModify = isSchoolAdmin || isPrincipal
  const queryClient = useQueryClient()
  const [feedback, setFeedback] = useState(null)

  // Add Guardian Modal State
  const [isAddGuardianModalOpen, setIsAddGuardianModalOpen] = useState(false)
  const [newGuardianName, setNewGuardianName] = useState('')
  const [newGuardianMobile, setNewGuardianMobile] = useState('')
  const [newGuardianEmail, setNewGuardianEmail] = useState('')
  const [newGuardianOccupation, setNewGuardianOccupation] = useState('')
  const [newGuardianAddress, setNewGuardianAddress] = useState('')
  const [newGuardianIsPrimary, setNewGuardianIsPrimary] = useState(false)
  const [addGuardianError, setAddGuardianError] = useState(null)

  // Edit Guardian Modal State
  const [editingGuardian, setEditingGuardian] = useState(null)
  const [editName, setEditName] = useState('')
  const [editMobile, setEditMobile] = useState('')
  const [editEmail, setEditEmail] = useState('')
  const [editOccupation, setEditOccupation] = useState('')
  const [editAddress, setEditAddress] = useState('')
  const [editError, setEditError] = useState(null)

  // Edit Relationship Modal State
  const [editingRelationship, setEditingRelationship] = useState(null)
  const [editRelType, setEditRelType] = useState('FATHER')
  const [relError, setRelError] = useState(null)

  // Guardian Portal Invitation Modal State
  const [invitationModalOpen, setInvitationModalOpen] = useState(false)
  const [activeInvitationData, setActiveInvitationData] = useState(null)
  const [activeInviteGuardian, setActiveInviteGuardian] = useState(null)

  // Fetch Family details
  const { data: family, isLoading, isError, error } = useQuery({
    queryKey: ['family', id],
    queryFn: () => guardiansApi.getFamily(id),
  })

  // Toggle Family Status
  const toggleStatusMutation = useMutation({
    mutationFn: () => guardiansApi.toggleFamilyStatus(id),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ['family', id] })
      queryClient.invalidateQueries({ queryKey: ['families'] })
      setFeedback({
        type: 'success',
        message: `Family status changed to ${updated.is_active ? 'Active' : 'Inactive'}.`,
      })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to update family status.',
      })
    },
  })

  // Change Primary Guardian
  const changePrimaryMutation = useMutation({
    mutationFn: (guardianId) => guardiansApi.changePrimaryGuardian(id, guardianId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['family', id] })
      queryClient.invalidateQueries({ queryKey: ['families'] })
      setFeedback({ type: 'success', message: 'Primary guardian updated successfully.' })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to change primary guardian.',
      })
    },
  })

  // Remove Guardian from Family
  const removeGuardianMutation = useMutation({
    mutationFn: (guardianId) => guardiansApi.removeGuardianFromFamily(id, guardianId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['family', id] })
      queryClient.invalidateQueries({ queryKey: ['families'] })
      setFeedback({ type: 'success', message: 'Guardian removed from family.' })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Cannot remove guardian.',
      })
    },
  })

  // Guardian Portal Invitation Mutations
  const generateGuardianInviteMutation = useMutation({
    mutationFn: ({ guardian, action }) => guardiansApi.manageGuardianInvitation(guardian.id, action),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['family', id] })
      setActiveInviteGuardian(variables.guardian)
      setActiveInvitationData(data)
      setInvitationModalOpen(true)
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to generate guardian invitation link.',
      })
    },
  })

  const revokeGuardianInviteMutation = useMutation({
    mutationFn: (guardianId) => guardiansApi.manageGuardianInvitation(guardianId, 'revoke'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['family', id] })
      setFeedback({ type: 'success', message: 'Pending guardian portal invitation revoked.' })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to revoke guardian invitation.',
      })
    },
  })

  // Add Guardian Mutation
  const addGuardianMutation = useMutation({
    mutationFn: (payload) => guardiansApi.addGuardianToFamily(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['family', id] })
      queryClient.invalidateQueries({ queryKey: ['families'] })
      setIsAddGuardianModalOpen(false)
      resetAddForm()
      setFeedback({ type: 'success', message: 'Guardian added to family.' })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp && typeof resp === 'object') {
        const first = Object.values(resp)[0]
        setAddGuardianError(Array.isArray(first) ? first[0] : String(first))
      } else {
        setAddGuardianError('Failed to add guardian.')
      }
    },
  })

  // Update Guardian Mutation
  const updateGuardianMutation = useMutation({
    mutationFn: ({ guardianId, data }) => guardiansApi.updateGuardian(guardianId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['family', id] })
      queryClient.invalidateQueries({ queryKey: ['families'] })
      setEditingGuardian(null)
      setFeedback({ type: 'success', message: 'Guardian profile updated.' })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp && typeof resp === 'object') {
        const first = Object.values(resp)[0]
        setEditError(Array.isArray(first) ? first[0] : String(first))
      } else {
        setEditError('Failed to update guardian.')
      }
    },
  })

  // Update Relationship Mutation
  const updateRelMutation = useMutation({
    mutationFn: ({ relationshipId, relationshipType }) =>
      guardiansApi.updateRelationship(relationshipId, relationshipType),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['family', id] })
      setEditingRelationship(null)
      setFeedback({ type: 'success', message: 'Relationship updated successfully.' })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      setRelError(err.response?.data?.detail || 'Failed to update relationship.')
    },
  })

  const resetAddForm = () => {
    setNewGuardianName('')
    setNewGuardianMobile('')
    setNewGuardianEmail('')
    setNewGuardianOccupation('')
    setNewGuardianAddress('')
    setNewGuardianIsPrimary(false)
    setAddGuardianError(null)
  }

  const handleAddGuardianSubmit = (e) => {
    e.preventDefault()
    setAddGuardianError(null)
    if (!newGuardianName.trim() || !newGuardianMobile.trim()) {
      setAddGuardianError('Full name and mobile number are required.')
      return
    }
    addGuardianMutation.mutate({
      full_name: newGuardianName.trim(),
      mobile_number: newGuardianMobile.trim(),
      email: newGuardianEmail.trim() || undefined,
      occupation: newGuardianOccupation.trim() || undefined,
      address: newGuardianAddress.trim() || undefined,
      is_primary: newGuardianIsPrimary,
    })
  }

  const handleOpenEditGuardian = (g) => {
    setEditingGuardian(g)
    setEditName(g.full_name || '')
    setEditMobile(g.mobile_number || '')
    setEditEmail(g.email || '')
    setEditOccupation(g.occupation || '')
    setEditAddress(g.address || '')
    setEditError(null)
  }

  const handleSaveGuardian = (e) => {
    e.preventDefault()
    if (!editingGuardian) return
    updateGuardianMutation.mutate({
      guardianId: editingGuardian.id,
      data: {
        full_name: editName.trim(),
        mobile_number: editMobile.trim(),
        email: editEmail.trim(),
        occupation: editOccupation.trim(),
        address: editAddress.trim(),
      },
    })
  }

  if (isLoading) {
    return (
      <div className="p-12 text-center text-muted-foreground max-w-7xl mx-auto">
        Loading family details...
      </div>
    )
  }

  if (isError || !family) {
    return (
      <div className="p-12 text-center text-rose-500 max-w-7xl mx-auto">
        <p className="font-semibold text-lg">Failed to load family dossier.</p>
        <p className="text-sm text-muted-foreground mt-1">{error?.response?.data?.detail || 'Record not found.'}</p>
        <Link
          to="/guardians"
          className="mt-4 inline-block px-4 py-2 bg-primary text-white rounded-xl text-xs font-semibold"
        >
          ← Return to Directory
        </Link>
      </div>
    )
  }

  const guardians = family.guardians || []
  const students = family.students || []
  const relationships = family.relationships || []

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Back Link */}
      <div>
        <Link
          to="/guardians"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-muted-foreground hover:text-foreground transition"
        >
          <span>← Back to Guardian Directory</span>
        </Link>
      </div>

      {feedback && (
        <Alert variant={feedback.type} onClose={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {/* Family Overview Header Card */}
      <div className="bg-background p-6 rounded-2xl border border-border shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-foreground">{family.display_name}</h1>
            {family.is_active ? (
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-primary/15 text-primary">
                Active
              </span>
            ) : (
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-muted text-muted-foreground">
                Inactive
              </span>
            )}
          </div>
          {family.family_label && (
            <p className="text-sm text-muted-foreground mt-0.5">Family Label: {family.family_label}</p>
          )}
          <div className="flex items-center gap-4 mt-2 text-xs text-muted-foreground">
            <span>{guardians.length} Registered Guardians</span>
            <span>•</span>
            <span>{students.length} Enrolled Children</span>
          </div>
        </div>

        {canModify && (
          <div className="flex items-center gap-2">
            <button
              onClick={() => {
                resetAddForm()
                setIsAddGuardianModalOpen(true)
              }}
              className="px-4 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-semibold shadow-xs transition cursor-pointer"
            >
              + Add Guardian
            </button>
            <button
              onClick={() => toggleStatusMutation.mutate()}
              disabled={toggleStatusMutation.isPending}
              className={`px-3 py-2 border rounded-xl text-xs font-medium transition cursor-pointer ${
                family.is_active
                  ? 'border-rose-200 text-rose-600 hover:bg-rose-50'
                  : 'border-primary/30 text-primary hover:bg-primary/10'
              }`}
            >
              {family.is_active ? 'Deactivate Family' : 'Activate Family'}
            </button>
          </div>
        )}
      </div>

      {/* Grid: Guardians and Enrolled Students */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Section 1: Family Guardians */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <h3 className="font-bold text-foreground text-base">Guardians in Family</h3>
            <span className="text-xs text-muted-foreground font-medium">{guardians.length} members</span>
          </div>

          <div className="space-y-3">
            {guardians.map((g) => {
              const isPrimary = family.primary_guardian_id === g.id || g.is_primary

              return (
                <div
                  key={g.id}
                  className={`p-4 rounded-xl border transition ${
                    isPrimary
                      ? 'border-primary/30 ring-2 ring-indigo-50 bg-primary/10/10'
                      : 'border-border bg-background'
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-sm text-foreground">{g.full_name}</span>
                        {isPrimary && (
                          <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 border border-amber-300">
                            ★ Primary Guardian
                          </span>
                        )}
                        {!g.is_active && (
                          <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-rose-50 text-rose-600 border border-rose-200">
                            Inactive
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-muted-foreground mt-1 space-y-0.5">
                        <div>
                          <span className="text-muted-foreground">Mobile:</span> {g.mobile_number}
                        </div>
                        {g.email && (
                          <div>
                            <span className="text-muted-foreground">Email:</span> {g.email}
                          </div>
                        )}
                        {g.occupation && (
                          <div>
                            <span className="text-muted-foreground">Occupation:</span> {g.occupation}
                          </div>
                        )}
                        <div className="pt-1.5 flex items-center flex-wrap gap-2">
                          {g.has_login ? (
                            <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/30">
                              Portal Login: <span className="font-mono font-semibold">@{g.username}</span>
                            </span>
                          ) : (
                            <>
                              <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-muted text-muted-foreground border border-border">
                                Portal: {g.latest_invitation?.status || 'No Account'}
                              </span>
                              {canModify && (
                                <button
                                  type="button"
                                  onClick={() =>
                                    generateGuardianInviteMutation.mutate({
                                      guardian: g,
                                      action: g.latest_invitation?.status === 'PENDING' ? 'regenerate' : 'generate',
                                    })
                                  }
                                  disabled={generateGuardianInviteMutation.isPending}
                                  className="text-[11px] font-semibold text-primary hover:text-primary underline cursor-pointer"
                                >
                                  {g.latest_invitation?.status === 'PENDING' ? 'Regenerate Invite' : 'Send Portal Invite'}
                                </button>
                              )}
                              {canModify && g.latest_invitation?.status === 'PENDING' && (
                                <button
                                  type="button"
                                  onClick={() => revokeGuardianInviteMutation.mutate(g.id)}
                                  disabled={revokeGuardianInviteMutation.isPending}
                                  className="text-[11px] font-medium text-rose-600 hover:text-rose-800 cursor-pointer"
                                >
                                  Revoke
                                </button>
                              )}
                            </>
                          )}
                        </div>
                      </div>
                    </div>

                    {canModify && (
                      <div className="flex flex-col items-end gap-1.5 shrink-0">
                        <button
                          onClick={() => handleOpenEditGuardian(g)}
                          className="text-xs font-semibold text-primary hover:text-primary cursor-pointer"
                        >
                          Edit
                        </button>
                        {!isPrimary && (
                          <>
                            <button
                              onClick={() => changePrimaryMutation.mutate(g.id)}
                              disabled={changePrimaryMutation.isPending}
                              className="text-xs font-medium text-amber-700 hover:text-amber-900 cursor-pointer"
                            >
                              Set as Primary
                            </button>
                            <button
                              onClick={() => {
                                if (window.confirm(`Remove '${g.full_name}' from this family?`)) {
                                  removeGuardianMutation.mutate(g.id)
                                }
                              }}
                              disabled={removeGuardianMutation.isPending}
                              className="text-xs font-medium text-rose-600 hover:text-rose-800 cursor-pointer"
                            >
                              Remove
                            </button>
                          </>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Section 2: Enrolled Children */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <h3 className="font-bold text-foreground text-base">Enrolled Children</h3>
            <span className="text-xs text-muted-foreground font-medium">{students.length} students</span>
          </div>

          {students.length === 0 ? (
            <div className="py-8 text-center text-sm text-muted-foreground">
              No students enrolled in this family unit yet.
              <p className="text-xs text-muted-foreground mt-1">
                Admit a student via Student Admission and link to this existing family.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {students.map((s) => (
                <div
                  key={s.id}
                  className="p-4 rounded-xl border border-border bg-background hover:border-border transition flex items-center justify-between gap-3"
                >
                  <div>
                    <Link
                      to={`/students/${s.id}`}
                      className="font-bold text-sm text-foreground hover:text-primary transition"
                    >
                      {s.full_name}
                    </Link>
                    <div className="text-xs text-muted-foreground mt-0.5">
                      Adm No: <span className="font-mono text-foreground">{s.admission_number}</span> • Class:{' '}
                      <span className="font-medium text-foreground">{s.class_name} ({s.section_name})</span>
                    </div>
                  </div>

                  <Link
                    to={`/students/${s.id}`}
                    className="text-xs font-semibold text-primary hover:text-primary shrink-0"
                  >
                    View Student →
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Section 3: Guardian–Child Relationship Matrix */}
      <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
        <div className="border-b border-border pb-3">
          <h3 className="font-bold text-foreground text-base">Guardian–Child Relationship Matrix</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Explicit relationship configurations between each guardian and child in this family unit.
          </p>
        </div>

        {relationships.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">
            No active student-guardian relationship linkages found.
          </div>
        ) : (
          <div className="overflow-x-auto border border-border rounded-xl">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-muted/50 text-foreground text-xs font-semibold uppercase">
                <tr>
                  <th className="px-4 py-3 text-left">Student</th>
                  <th className="px-4 py-3 text-left">Guardian</th>
                  <th className="px-4 py-3 text-left">Relationship</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-background">
                {relationships.map((rel) => (
                  <tr key={rel.id} className="hover:bg-muted/50">
                    <td className="px-4 py-3 font-semibold text-foreground">
                      <Link to={`/students/${rel.student_id}`} className="hover:text-primary">
                        {rel.student_name}
                      </Link>
                    </td>
                    <td className="px-4 py-3 text-foreground">{rel.guardian_name}</td>
                    <td className="px-4 py-3">
                      <span className="inline-flex px-2 py-0.5 rounded-full text-xs font-semibold bg-primary/10 text-primary border border-primary/30">
                        {rel.relationship_type_display || rel.relationship_type}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      {canModify && (
                        <button
                          onClick={() => {
                            setEditingRelationship(rel)
                            setEditRelType(rel.relationship_type)
                            setRelError(null)
                          }}
                          className="text-xs font-semibold text-primary hover:text-primary cursor-pointer"
                        >
                          Change Relationship
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modal 1: Add Guardian to Family */}
      <Modal
        isOpen={isAddGuardianModalOpen}
        onClose={() => setIsAddGuardianModalOpen(false)}
        title="Add Guardian to Family"
        maxWidth="max-w-md"
      >
        <form onSubmit={handleAddGuardianSubmit} className="space-y-4">
          {addGuardianError && (
            <Alert variant="danger" onClose={() => setAddGuardianError(null)}>
              {addGuardianError}
            </Alert>
          )}

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Full Name <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              required
              className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
              value={newGuardianName}
              onChange={(e) => setNewGuardianName(e.target.value)}
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                Mobile Number <span className="text-rose-500">*</span>
              </label>
              <input
                type="tel"
                required
                className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
                value={newGuardianMobile}
                onChange={(e) => setNewGuardianMobile(e.target.value)}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">Email</label>
              <input
                type="email"
                className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
                value={newGuardianEmail}
                onChange={(e) => setNewGuardianEmail(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">Occupation</label>
            <input
              type="text"
              className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
              value={newGuardianOccupation}
              onChange={(e) => setNewGuardianOccupation(e.target.value)}
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">Address</label>
            <textarea
              rows={2}
              className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
              value={newGuardianAddress}
              onChange={(e) => setNewGuardianAddress(e.target.value)}
            />
          </div>

          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="setPrimaryChk"
              checked={newGuardianIsPrimary}
              onChange={(e) => setNewGuardianIsPrimary(e.target.checked)}
              className="rounded-sm border-border text-primary focus:ring-ring"
            />
            <label htmlFor="setPrimaryChk" className="text-xs font-medium text-foreground">
              Set as primary guardian for this family
            </label>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-border">
            <button
              type="button"
              onClick={() => setIsAddGuardianModalOpen(false)}
              className="px-4 py-2 border border-border rounded-xl text-xs font-medium text-foreground hover:bg-muted/50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={addGuardianMutation.isPending}
              className="px-4 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-semibold shadow-xs cursor-pointer"
            >
              {addGuardianMutation.isPending ? 'Adding...' : 'Add Guardian'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Modal 2: Edit Guardian Profile */}
      <Modal
        isOpen={Boolean(editingGuardian)}
        onClose={() => setEditingGuardian(null)}
        title="Edit Guardian Profile"
        maxWidth="max-w-md"
      >
        <form onSubmit={handleSaveGuardian} className="space-y-4">
          {editError && (
            <Alert variant="danger" onClose={() => setEditError(null)}>
              {editError}
            </Alert>
          )}

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Full Name <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              required
              className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                Mobile Number <span className="text-rose-500">*</span>
              </label>
              <input
                type="tel"
                required
                className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
                value={editMobile}
                onChange={(e) => setEditMobile(e.target.value)}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">Email</label>
              <input
                type="email"
                className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
                value={editEmail}
                onChange={(e) => setEditEmail(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">Occupation</label>
            <input
              type="text"
              className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
              value={editOccupation}
              onChange={(e) => setEditOccupation(e.target.value)}
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">Address</label>
            <textarea
              rows={2}
              className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
              value={editAddress}
              onChange={(e) => setEditAddress(e.target.value)}
            />
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-border">
            <button
              type="button"
              onClick={() => setEditingGuardian(null)}
              className="px-4 py-2 border border-border rounded-xl text-xs font-medium text-foreground hover:bg-muted/50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={updateGuardianMutation.isPending}
              className="px-4 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-semibold shadow-xs cursor-pointer"
            >
              {updateGuardianMutation.isPending ? 'Saving...' : 'Save Profile'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Modal 3: Change Relationship Type */}
      <Modal
        isOpen={Boolean(editingRelationship)}
        onClose={() => setEditingRelationship(null)}
        title="Edit Relationship Configuration"
        maxWidth="max-w-md"
      >
        <form
          onSubmit={(e) => {
            e.preventDefault()
            if (!editingRelationship) return
            updateRelMutation.mutate({
              relationshipId: editingRelationship.id,
              relationshipType: editRelType,
            })
          }}
          className="space-y-4"
        >
          {relError && (
            <Alert variant="danger" onClose={() => setRelError(null)}>
              {relError}
            </Alert>
          )}

          <div>
            <p className="text-xs text-muted-foreground mb-2">
              Configure relationship of <strong>{editingRelationship?.guardian_name}</strong> to{' '}
              <strong>{editingRelationship?.student_name}</strong>:
            </p>

            <AppSelect
              value={editRelType}
              onChange={(e) => setEditRelType(e.target.value)}
              className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
            >
              {RELATIONSHIP_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </AppSelect>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-border">
            <button
              type="button"
              onClick={() => setEditingRelationship(null)}
              className="px-4 py-2 border border-border rounded-xl text-xs font-medium text-foreground hover:bg-muted/50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={updateRelMutation.isPending}
              className="px-4 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-semibold shadow-xs cursor-pointer"
            >
              {updateRelMutation.isPending ? 'Saving...' : 'Update Relationship'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Guardian Invitation Link Modal */}
      {activeInvitationData && activeInviteGuardian && (
        <SingleInvitationModal
          isOpen={invitationModalOpen}
          onClose={() => setInvitationModalOpen(false)}
          title="Guardian Portal Invitation Link"
          personLabel="Guardian"
          personName={activeInviteGuardian.full_name}
          identifier={activeInviteGuardian.mobile_number}
          invitation={activeInvitationData}
          invitePathPrefix="/guardian-invite"
          onRegenerate={() =>
            generateGuardianInviteMutation.mutate({
              guardian: activeInviteGuardian,
              action: 'regenerate',
            })
          }
        />
      )}
    </div>
  )
}

export default GuardianDetailPage
