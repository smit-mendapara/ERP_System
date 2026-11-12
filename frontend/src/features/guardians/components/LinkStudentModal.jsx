import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import Modal from '../../../components/ui/Modal'
import Button from '../../../components/ui/Button'
import Alert from '../../../components/ui/Alert'
import studentsApi from '../../students/api/studentsApi'
import guardiansApi from '../api/guardiansApi'

export function LinkStudentModal({ isOpen, onClose, guardianId, guardianName, onSuccess }) {
  const queryClient = useQueryClient()
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedStudentId, setSelectedStudentId] = useState('')
  const [relationshipType, setRelationshipType] = useState('FATHER')
  const [isPrimary, setIsPrimary] = useState(false)
  const [error, setError] = useState(null)

  // Search students
  const { data: studentsResponse = {}, isLoading: isSearching } = useQuery({
    queryKey: ['students-lookup', searchTerm],
    queryFn: () => studentsApi.getStudents({ search: searchTerm.trim(), page_size: 15 }),
    enabled: isOpen,
  })

  const studentList = studentsResponse.results || []

  const mutation = useMutation({
    mutationFn: (payload) => guardiansApi.linkStudentToGuardian(guardianId, payload),
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ['guardian', guardianId] })
      queryClient.invalidateQueries({ queryKey: ['guardians'] })
      if (onSuccess) onSuccess(saved)
      handleClose()
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp && typeof resp === 'object') {
        const first = Object.values(resp)[0]
        setError(Array.isArray(first) ? first[0] : String(first))
      } else {
        setError('Failed to link student to guardian.')
      }
    },
  })

  const handleClose = () => {
    setSelectedStudentId('')
    setSearchTerm('')
    setRelationshipType('FATHER')
    setIsPrimary(false)
    setError(null)
    onClose()
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    setError(null)

    if (!selectedStudentId) {
      setError('Please select a student to link.')
      return
    }

    mutation.mutate({
      student_id: selectedStudentId,
      relationship_type: relationshipType,
      is_primary_contact: isPrimary,
    })
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title={`Link Student to ${guardianName || 'Guardian'}`}
      maxWidth="max-w-lg"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <Alert variant="danger" onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Search Student (by Name or Admission No.)
          </label>
          <input
            type="text"
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            placeholder="Type at least 2 characters to filter..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Select Student *
          </label>
          {isSearching ? (
            <div className="text-xs text-slate-500 py-2">Searching directory...</div>
          ) : studentList.length === 0 ? (
            <div className="text-xs text-amber-700 bg-amber-50 p-2.5 rounded-lg border border-amber-200">
              No matching enrolled students found. Adjust search term.
            </div>
          ) : (
            <select
              value={selectedStudentId}
              onChange={(e) => setSelectedStudentId(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 bg-white"
              required
            >
              <option value="">-- Choose a student --</option>
              {studentList.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name} ({s.admission_number}) - {s.current_class_name || 'Enrolled'}
                </option>
              ))}
            </select>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Relationship Type *
          </label>
          <select
            value={relationshipType}
            onChange={(e) => setRelationshipType(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 bg-white"
          >
            <option value="FATHER">Father</option>
            <option value="MOTHER">Mother</option>
            <option value="GUARDIAN">Guardian (Legal / Foster)</option>
            <option value="OTHER">Other Relative / Emergency Contact</option>
          </select>
        </div>

        <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="is_primary_checkbox"
              checked={isPrimary}
              onChange={(e) => setIsPrimary(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 cursor-pointer"
            />
            <label htmlFor="is_primary_checkbox" className="text-sm font-medium text-slate-900 cursor-pointer">
              Set as Primary Contact for this student
            </label>
          </div>
          <p className="text-xs text-slate-500 pl-6">
            If checked, any existing primary contact for this student will become non-primary while preserving their relationship.
          </p>
        </div>

        <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
          <Button type="button" variant="secondary" onClick={handleClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" disabled={mutation.isPending || !selectedStudentId}>
            {mutation.isPending ? 'Linking...' : 'Link Student'}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

export default LinkStudentModal

