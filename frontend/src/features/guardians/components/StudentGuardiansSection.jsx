import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'
import guardiansApi from '../api/guardiansApi'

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

export function StudentGuardiansSection({ studentId, studentName, familyId, familyName }) {
  const queryClient = useQueryClient()
  const [editingRel, setEditingRel] = useState(null)
  const [selectedRelType, setSelectedRelType] = useState('FATHER')
  const [feedback, setFeedback] = useState(null)

  // Fetch student's guardians
  const { data: guardians = [], isLoading, isError, error } = useQuery({
    queryKey: ['student-guardians', studentId],
    queryFn: () => guardiansApi.getStudentGuardians(studentId),
  })

  // Update Relationship Mutation
  const updateRelMutation = useMutation({
    mutationFn: ({ relationshipId, relationshipType }) =>
      guardiansApi.updateRelationship(relationshipId, relationshipType),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['student-guardians', studentId] })
      setFeedback({ type: 'success', message: 'Guardian relationship updated successfully.' })
      setTimeout(() => setFeedback(null), 3500)
      setEditingRel(null)
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to update relationship.',
      })
    },
  })

  const handleOpenEdit = (rel) => {
    setEditingRel(rel)
    setSelectedRelType(rel.relationship_type || 'FATHER')
  }

  const handleSaveRelationship = (e) => {
    e.preventDefault()
    if (!editingRel) return
    updateRelMutation.mutate({
      relationshipId: editingRel.id || editingRel.relationship_id,
      relationshipType: selectedRelType,
    })
  }

  return (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-bold text-foreground">Guardians & Family Contacts</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Registered family guardians, relationship roles, and contact points for {studentName}.
          </p>
        </div>

        {familyId && (
          <Link
            to={`/guardians/${familyId}`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-primary/10 hover:bg-primary/15 text-primary rounded-xl text-xs font-semibold transition cursor-pointer self-start sm:self-auto"
          >
            <span>View Family Dossier & Siblings →</span>
          </Link>
        )}
      </div>

      {/* Family Banner */}
      {familyName && (
        <div className="p-4 bg-muted/50 border border-border rounded-xl flex items-center justify-between">
          <div>
            <span className="text-xs text-muted-foreground font-medium block">Associated Family Unit</span>
            <span className="text-sm font-bold text-foreground">{familyName}</span>
          </div>
          {familyId && (
            <Link
              to={`/guardians/${familyId}`}
              className="text-xs font-semibold text-primary hover:text-primary"
            >
              Manage Family
            </Link>
          )}
        </div>
      )}

      {feedback && (
        <Alert variant={feedback.type} onClose={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {/* Guardians List */}
      {isLoading ? (
        <div className="p-8 text-center text-muted-foreground text-sm">Loading guardian records...</div>
      ) : isError ? (
        <div className="p-8 text-center text-rose-500 text-sm">
          Failed to load guardian records. {error?.response?.data?.detail || ''}
        </div>
      ) : guardians.length === 0 ? (
        <div className="p-10 text-center bg-muted/50 border border-dashed border-border rounded-2xl">
          <svg className="w-10 h-10 mx-auto text-muted-foreground/70 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
          </svg>
          <p className="text-sm font-semibold text-foreground">No Guardians Linked Yet</p>
          <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto">
            This student has no associated guardians recorded. Manage family details from the Guardian Management directory.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {guardians.map((rel) => {
            const guardianName = rel.guardian_name || rel.full_name || 'Guardian'
            const isPrimary = rel.is_primary || rel.is_primary_contact
            const phone = rel.mobile_number || '—'

            return (
              <div
                key={rel.id || rel.relationship_id}
                className={`p-5 rounded-2xl border transition bg-background flex flex-col justify-between ${
                  isPrimary
                    ? 'border-primary/30 ring-2 ring-indigo-100 shadow-xs'
                    : 'border-border hover:border-border'
                }`}
              >
                <div>
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-muted text-foreground flex items-center justify-center font-bold text-sm">
                        {guardianName.charAt(0).toUpperCase()}
                      </div>
                      <div>
                        {familyId ? (
                          <Link
                            to={`/guardians/${familyId}`}
                            className="text-sm font-bold text-foreground hover:text-primary transition"
                          >
                            {guardianName}
                          </Link>
                        ) : (
                          <span className="text-sm font-bold text-foreground">{guardianName}</span>
                        )}
                        <div className="flex items-center gap-1.5 mt-0.5">
                          <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/30">
                            {rel.relationship_type_display || rel.relationship_type}
                          </span>
                          {rel.is_active === false && (
                            <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-rose-50 text-rose-600 border border-rose-200">
                              Inactive
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    {isPrimary && (
                      <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 border border-amber-300 flex items-center gap-1">
                        ★ Primary Guardian
                      </span>
                    )}
                  </div>

                  <div className="space-y-1.5 text-xs text-muted-foreground pt-2 border-t border-border">
                    <div className="flex items-center gap-2">
                      <span className="text-muted-foreground font-medium w-16">Phone:</span>
                      <span className="font-semibold text-foreground">{phone}</span>
                    </div>

                    {rel.email && (
                      <div className="flex items-center gap-2">
                        <span className="text-muted-foreground font-medium w-16">Email:</span>
                        <span className="text-foreground">{rel.email}</span>
                      </div>
                    )}

                    {rel.occupation && (
                      <div className="flex items-center gap-2">
                        <span className="text-muted-foreground font-medium w-16">Occupation:</span>
                        <span className="text-foreground">{rel.occupation}</span>
                      </div>
                    )}

                    {rel.address && (
                      <div className="flex items-start gap-2 pt-0.5">
                        <span className="text-muted-foreground font-medium w-16 shrink-0">Address:</span>
                        <span className="text-muted-foreground line-clamp-2">{rel.address}</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-4 pt-3 border-t border-border flex items-center justify-between text-xs">
                  <button
                    onClick={() => handleOpenEdit(rel)}
                    className="font-medium text-primary hover:text-primary cursor-pointer"
                  >
                    Edit Relationship Type
                  </button>

                  {familyId && (
                    <Link
                      to={`/guardians/${familyId}`}
                      className="text-muted-foreground hover:text-foreground font-medium"
                    >
                      Family Profile →
                    </Link>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Edit Relationship Modal */}
      <Modal
        isOpen={Boolean(editingRel)}
        onClose={() => setEditingRel(null)}
        title={`Edit Relationship for ${editingRel?.guardian_name || editingRel?.full_name}`}
        maxWidth="max-w-md"
      >
        <form onSubmit={handleSaveRelationship} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-foreground mb-1">
              Relationship to {studentName}
            </label>
            <AppSelect
              value={selectedRelType}
              onChange={(e) => setSelectedRelType(e.target.value)}
              className="w-full px-3 py-2 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
            >
              {RELATIONSHIP_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </AppSelect>
            <p className="text-xs text-muted-foreground mt-1.5">
              Specific relationship of this guardian to this individual student.
            </p>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-border">
            <button
              type="button"
              onClick={() => setEditingRel(null)}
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
    </div>
  )
}

export default StudentGuardiansSection
