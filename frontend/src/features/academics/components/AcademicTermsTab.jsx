import React, { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import academicsApi from '../api/academicsApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'

import AppSelect from '@/components/ui/AppSelect'
const termSchema = z.object({
  name: z.string().min(2, 'Term name is required (e.g. Term 1, Semester 1)'),
  start_date: z.string().min(10, 'Start date is required'),
  end_date: z.string().min(10, 'End date is required'),
  display_order: z.coerce.number().min(1, 'Display order must be at least 1').default(1),
}).refine((data) => new Date(data.end_date) > new Date(data.start_date), {
  message: 'End date must be strictly after start date',
  path: ['end_date'],
})

export function AcademicTermsTab() {
  const queryClient = useQueryClient()
  const [selectedYearId, setSelectedYearId] = useState('')
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [feedback, setFeedback] = useState(null)

  const { data: years = [] } = useQuery({
    queryKey: ['academicYears'],
    queryFn: academicsApi.getAcademicYears,
  })

  // Auto-select active year or first available
  useEffect(() => {
    if (!selectedYearId && years.length > 0) {
      const activeYear = years.find((y) => y.is_active) || years[0]
      setSelectedYearId(activeYear.id)
    }
  }, [years, selectedYearId])

  const selectedYear = years.find((y) => y.id === selectedYearId)

  const { data: terms = [], isLoading, isError, error } = useQuery({
    queryKey: ['academicTerms', selectedYearId],
    queryFn: () => academicsApi.getAcademicTerms(selectedYearId),
    enabled: Boolean(selectedYearId),
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(termSchema),
    defaultValues: {
      name: '',
      start_date: '',
      end_date: '',
      display_order: 1,
    },
  })

  const createMutation = useMutation({
    mutationFn: (data) => academicsApi.createAcademicTerm({ ...data, academic_year: selectedYearId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academicTerms', selectedYearId] })
      queryClient.invalidateQueries({ queryKey: ['academicYears'] })
      setIsModalOpen(false)
      reset()
      setFeedback({ type: 'success', message: 'Academic term created successfully.' })
    },
    onError: (err) => {
      const msg =
        err.response?.data?.non_field_errors?.[0] ||
        err.response?.data?.name?.[0] ||
        err.response?.data?.end_date?.[0] ||
        err.response?.data?.detail ||
        'Failed to create academic term.'
      setFeedback({ type: 'error', message: msg })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: academicsApi.deleteAcademicTerm,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academicTerms', selectedYearId] })
      queryClient.invalidateQueries({ queryKey: ['academicYears'] })
      setFeedback({ type: 'success', message: 'Academic term deleted.' })
    },
    onError: (err) => {
      setFeedback({ type: 'error', message: err.response?.data?.detail || 'Failed to delete term.' })
    },
  })

  const onSubmit = (values) => {
    setFeedback(null)
    createMutation.mutate(values)
  }

  const handleDelete = (term) => {
    if (window.confirm(`Delete term '${term.name}'?`)) {
      deleteMutation.mutate(term.id)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-semibold text-foreground">Academic Terms</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Configure examination or semester terms within an academic year.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <AppSelect
            value={selectedYearId}
            onChange={(e) => setSelectedYearId(e.target.value)}
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground shadow-xs focus:border-primary focus:outline-hidden"
          >
            {years.map((y) => (
              <option key={y.id} value={y.id}>
                {y.name} {y.is_active ? '(Active)' : ''}
              </option>
            ))}
          </AppSelect>
          <Button onClick={() => setIsModalOpen(true)} disabled={!selectedYearId}>
            + Add Term
          </Button>
        </div>
      </div>

      {feedback && (
        <Alert type={feedback.type}>
          {feedback.message}
        </Alert>
      )}

      {!selectedYearId ? (
        <Alert type="info">Please create an Academic Year first to manage its terms.</Alert>
      ) : isLoading ? (
        <div className="p-8 text-center text-sm text-muted-foreground">Loading terms...</div>
      ) : isError ? (
        <Alert type="error" title="Error Loading Terms">
          {error?.response?.data?.detail || 'Could not retrieve terms.'}
        </Alert>
      ) : terms.length === 0 ? (
        <div className="p-12 text-center border-2 border-dashed border-border rounded-xl">
          <p className="text-sm font-medium text-foreground">No terms defined for {selectedYear?.name}.</p>
          <p className="text-xs text-muted-foreground mt-1">Add terms such as Term 1, Term 2, or Semesters.</p>
        </div>
      ) : (
        <div className="overflow-x-auto border border-border rounded-xl bg-background shadow-xs">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              <tr>
                <th className="px-4 py-3">Order</th>
                <th className="px-4 py-3">Term Name</th>
                <th className="px-4 py-3">Start Date</th>
                <th className="px-4 py-3">End Date</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {terms.map((term) => (
                <tr key={term.id} className="hover:bg-muted/50 transition">
                  <td className="px-4 py-3 font-mono text-xs text-muted-foreground">{term.display_order}</td>
                  <td className="px-4 py-3 font-semibold text-foreground">{term.name}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{term.start_date}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{term.end_date}</td>
                  <td className="px-4 py-3 text-right">
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-rose-600 hover:text-rose-700 hover:bg-rose-50"
                      onClick={() => handleDelete(term)}
                      loading={deleteMutation.isPending && deleteMutation.variables === term.id}
                    >
                      Delete
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Create Term Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title={`Add Term to ${selectedYear?.name}`}>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input
            label="Term Name"
            required
            placeholder="e.g. Term 1, Midterm, Second Semester"
            {...register('name')}
            error={errors.name?.message}
          />

          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Start Date"
              type="date"
              required
              {...register('start_date')}
              error={errors.start_date?.message}
            />
            <Input
              label="End Date"
              type="date"
              required
              {...register('end_date')}
              error={errors.end_date?.message}
            />
          </div>

          <Input
            label="Display Sequence Order"
            type="number"
            {...register('display_order')}
            error={errors.display_order?.message}
            helperText="Numerical sequence for chronological ordering"
          />

          {selectedYear && (
            <div className="text-xs text-muted-foreground bg-muted/50 p-2.5 rounded-lg border border-border">
              Parent Year Range: <strong>{selectedYear.start_date}</strong> to <strong>{selectedYear.end_date}</strong>
            </div>
          )}

          <div className="flex justify-end space-x-3 pt-4 border-t border-border">
            <Button variant="secondary" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={createMutation.isPending}>
              Add Term
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

export default AcademicTermsTab

