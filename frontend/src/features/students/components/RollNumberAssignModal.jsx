import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import studentsApi from '../api/studentsApi'
import Modal from '@/components/ui/AppModal'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import Alert from '@/components/ui/AppAlert'

export function RollNumberAssignModal({
  isOpen,
  onClose,
  academicYearId,
  academicClassId,
  sectionId,
  yearName,
  className,
  sectionName,
}) {
  const queryClient = useQueryClient()
  const [feedback, setFeedback] = useState(null)

  // Fetch Roll Number Status
  const {
    data: statusData,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ['rollNumberStatus', academicYearId, academicClassId, sectionId],
    queryFn: () =>
      studentsApi.getRollNumbersStatus({
        academic_year: academicYearId,
        academic_class: academicClassId,
        section: sectionId,
      }),
    enabled: Boolean(isOpen && academicYearId && academicClassId && sectionId),
  })

  // Assign Roll Numbers Mutation
  const assignMutation = useMutation({
    mutationFn: () =>
      studentsApi.assignRollNumbers({
        academic_year: academicYearId,
        academic_class: academicClassId,
        section: sectionId,
      }),
    onSuccess: (result) => {
      refetch()
      queryClient.invalidateQueries({ queryKey: ['students'] })
      setFeedback({
        type: 'success',
        message: `Successfully assigned roll numbers to ${result.assigned_count} student(s).`,
      })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to assign roll numbers.',
      })
    },
  })

  const total = statusData?.total_enrolled ?? 0
  const alreadyAssigned = statusData?.already_assigned_count ?? 0
  const awaiting = statusData?.awaiting_assignment_count ?? 0
  const students = statusData?.students || []

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Bulk Roll Number Assignment"
    >
      <div className="space-y-5">
        {/* Cohort Header */}
        <div className="p-3 bg-muted/50 border border-border rounded-xl flex flex-wrap items-center justify-between gap-3 text-xs">
          <div>
            <span className="text-muted-foreground font-medium">Academic Year:</span>{' '}
            <span className="font-bold text-foreground">{yearName || '—'}</span>
          </div>
          <div>
            <span className="text-muted-foreground font-medium">Class Offering:</span>{' '}
            <span className="font-bold text-foreground">{className || '—'}</span>
          </div>
          <div>
            <span className="text-muted-foreground font-medium">Section Cohort:</span>{' '}
            <span className="font-bold text-primary">Section {sectionName || '—'}</span>
          </div>
        </div>

        {feedback && (
          <Alert variant={feedback.type} onClose={() => setFeedback(null)}>
            {feedback.message}
          </Alert>
        )}

        {isLoading ? (
          <div className="py-8 text-center text-sm text-muted-foreground">
            Loading section enrolment status...
          </div>
        ) : isError ? (
          <div className="py-6 text-center text-sm text-destructive">
            Failed to retrieve section roll number status.
          </div>
        ) : (
          <>
            {/* Metric Summary Cards */}
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="p-3 bg-muted/50 rounded-xl border border-border">
                <span className="text-[11px] font-semibold text-muted-foreground uppercase block">
                  Enrolled Students
                </span>
                <span className="text-xl font-bold text-foreground mt-1 block">{total}</span>
              </div>
              <div className="p-3 bg-primary/10 rounded-xl border border-primary/30">
                <span className="text-[11px] font-semibold text-primary uppercase block">
                  Assigned
                </span>
                <span className="text-xl font-bold text-primary mt-1 block">
                  {alreadyAssigned}
                </span>
              </div>
              <div className="p-3 bg-amber-50 rounded-xl border border-amber-200">
                <span className="text-[11px] font-semibold text-amber-700 uppercase block">
                  Awaiting Roll No
                </span>
                <span className="text-xl font-bold text-amber-800 mt-1 block">{awaiting}</span>
              </div>
            </div>

            {/* Explanatory Notice */}
            <div className="p-3 bg-primary/10/60 border border-primary/30 rounded-xl text-xs text-indigo-950 space-y-1">
              <div className="font-bold text-primary flex items-center gap-1.5">
                <span>Immutability &amp; Ordering Rule:</span>
              </div>
              <p>
                Unassigned students will be ordered alphabetically according to your configured School Setting and assigned sequential roll numbers starting from the next available number. Existing roll numbers will never be changed.
              </p>
            </div>

            {/* Student Roster Preview */}
            <div className="border border-border rounded-xl overflow-hidden max-h-56 overflow-y-auto">
              <table className="min-w-full divide-y divide-slate-200 text-xs">
                <thead className="bg-muted/50 text-muted-foreground font-semibold sticky top-0">
                  <tr>
                    <th className="px-3 py-2 text-left">Student Name</th>
                    <th className="px-3 py-2 text-left">Admission No</th>
                    <th className="px-3 py-2 text-center">Roll No</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-background">
                  {students.map((st) => (
                    <tr key={st.enrolment_id} className="hover:bg-muted/50">
                      <td className="px-3 py-2 font-medium text-foreground">{st.student_name}</td>
                      <td className="px-3 py-2 font-mono text-muted-foreground">{st.admission_number}</td>
                      <td className="px-3 py-2 text-center">
                        {st.roll_number ? (
                          <span className="font-mono font-bold text-foreground">
                            {st.roll_number}
                          </span>
                        ) : (
                          <Badge variant="neutral">Unassigned</Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                  {students.length === 0 && (
                    <tr>
                      <td colSpan={3} className="px-3 py-4 text-center text-muted-foreground italic">
                        No active students enrolled in this section.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Action Bar */}
            <div className="pt-3 border-t border-border flex items-center justify-between">
              <span className="text-xs text-muted-foreground">
                {awaiting > 0
                  ? `${awaiting} student(s) ready for assignment.`
                  : 'All enrolled students already have assigned roll numbers.'}
              </span>

              <div className="flex items-center gap-2">
                <Button variant="secondary" onClick={onClose}>
                  Close
                </Button>
                <Button
                  variant="primary"
                  onClick={() => assignMutation.mutate()}
                  disabled={assignMutation.isPending || awaiting === 0}
                  className="bg-primary hover:bg-primary/90"
                >
                  {assignMutation.isPending
                    ? 'Assigning...'
                    : `Assign Roll Numbers (${awaiting})`}
                </Button>
              </div>
            </div>
          </>
        )}
      </div>
    </Modal>
  )
}

export default RollNumberAssignModal
