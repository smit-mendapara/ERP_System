import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import studentsApi from '../api/studentsApi'
import Modal from '../../../components/ui/Modal'
import Button from '../../../components/ui/Button'
import Badge from '../../../components/ui/Badge'
import Alert from '../../../components/ui/Alert'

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
        <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex flex-wrap items-center justify-between gap-3 text-xs">
          <div>
            <span className="text-slate-500 font-medium">Academic Year:</span>{' '}
            <span className="font-bold text-slate-800">{yearName || '—'}</span>
          </div>
          <div>
            <span className="text-slate-500 font-medium">Class Offering:</span>{' '}
            <span className="font-bold text-slate-800">{className || '—'}</span>
          </div>
          <div>
            <span className="text-slate-500 font-medium">Section Cohort:</span>{' '}
            <span className="font-bold text-indigo-700">Section {sectionName || '—'}</span>
          </div>
        </div>

        {feedback && (
          <Alert variant={feedback.type} onClose={() => setFeedback(null)}>
            {feedback.message}
          </Alert>
        )}

        {isLoading ? (
          <div className="py-8 text-center text-sm text-slate-500">
            Loading section enrolment status...
          </div>
        ) : isError ? (
          <div className="py-6 text-center text-sm text-red-500">
            Failed to retrieve section roll number status.
          </div>
        ) : (
          <>
            {/* Metric Summary Cards */}
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                <span className="text-[11px] font-semibold text-slate-500 uppercase block">
                  Enrolled Students
                </span>
                <span className="text-xl font-bold text-slate-900 mt-1 block">{total}</span>
              </div>
              <div className="p-3 bg-emerald-50 rounded-xl border border-emerald-200">
                <span className="text-[11px] font-semibold text-emerald-700 uppercase block">
                  Assigned
                </span>
                <span className="text-xl font-bold text-emerald-800 mt-1 block">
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
            <div className="p-3 bg-indigo-50/60 border border-indigo-100 rounded-xl text-xs text-indigo-950 space-y-1">
              <div className="font-bold text-indigo-900 flex items-center gap-1.5">
                <span>Immutability &amp; Ordering Rule:</span>
              </div>
              <p>
                Unassigned students will be ordered alphabetically according to your configured School Setting and assigned sequential roll numbers starting from the next available number. Existing roll numbers will never be changed.
              </p>
            </div>

            {/* Student Roster Preview */}
            <div className="border border-slate-200 rounded-xl overflow-hidden max-h-56 overflow-y-auto">
              <table className="min-w-full divide-y divide-slate-200 text-xs">
                <thead className="bg-slate-50 text-slate-600 font-semibold sticky top-0">
                  <tr>
                    <th className="px-3 py-2 text-left">Student Name</th>
                    <th className="px-3 py-2 text-left">Admission No</th>
                    <th className="px-3 py-2 text-center">Roll No</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {students.map((st) => (
                    <tr key={st.enrolment_id} className="hover:bg-slate-50/60">
                      <td className="px-3 py-2 font-medium text-slate-900">{st.student_name}</td>
                      <td className="px-3 py-2 font-mono text-slate-600">{st.admission_number}</td>
                      <td className="px-3 py-2 text-center">
                        {st.roll_number ? (
                          <span className="font-mono font-bold text-slate-900">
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
                      <td colSpan={3} className="px-3 py-4 text-center text-slate-400 italic">
                        No active students enrolled in this section.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Action Bar */}
            <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
              <span className="text-xs text-slate-500">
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
                  className="bg-indigo-600 hover:bg-indigo-700"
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
