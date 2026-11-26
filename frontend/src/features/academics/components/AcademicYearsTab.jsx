import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import academicsApi from '../api/academicsApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Badge from '@/components/ui/AppBadge'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'

const yearSchema = z.object({
  name: z.string().min(2, 'Name is required (e.g. 2026–2027)'),
  start_date: z.string().min(10, 'Start date is required'),
  end_date: z.string().min(10, 'End date is required'),
  is_active: z.boolean().default(false),
}).refine((data) => new Date(data.end_date) > new Date(data.start_date), {
  message: 'End date must be strictly after start date',
  path: ['end_date'],
})

export function AcademicYearsTab() {
  const queryClient = useQueryClient()
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [feedback, setFeedback] = useState(null)

  const { data: years = [], isLoading, isError, error } = useQuery({
    queryKey: ['academicYears'],
    queryFn: academicsApi.getAcademicYears,
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(yearSchema),
    defaultValues: {
      name: '',
      start_date: '',
      end_date: '',
      is_active: false,
    },
  })

  const createMutation = useMutation({
    mutationFn: academicsApi.createAcademicYear,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academicYears'] })
      setIsModalOpen(false)
      reset()
      setFeedback({ type: 'success', message: 'Academic year created successfully.' })
    },
    onError: (err) => {
      const msg = err.response?.data?.name?.[0] || err.response?.data?.end_date?.[0] || err.response?.data?.detail || 'Failed to create academic year.'
      setFeedback({ type: 'error', message: msg })
    },
  })

  const activateMutation = useMutation({
    mutationFn: academicsApi.activateAcademicYear,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academicYears'] })
      setFeedback({ type: 'success', message: 'Academic year activated successfully.' })
    },
    onError: (err) => {
      setFeedback({ type: 'error', message: err.response?.data?.detail || 'Failed to activate academic year.' })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: academicsApi.deleteAcademicYear,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academicYears'] })
      setFeedback({ type: 'success', message: 'Academic year deleted successfully.' })
    },
    onError: (err) => {
      setFeedback({ type: 'error', message: err.response?.data?.detail || 'Cannot delete academic year.' })
    },
  })

  const onSubmit = (values) => {
    setFeedback(null)
    createMutation.mutate(values)
  }

  const handleDelete = (year) => {
    if (window.confirm(`Are you sure you want to delete Academic Year '${year.name}'?`)) {
      deleteMutation.mutate(year.id)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-semibold text-foreground">Academic Years</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Manage academic sessions. Only one year can be active at a time.
          </p>
        </div>
        <Button onClick={() => setIsModalOpen(true)}>
          + Create Academic Year
        </Button>
      </div>

      {feedback && (
        <Alert type={feedback.type}>
          {feedback.message}
        </Alert>
      )}

      {isLoading ? (
        <div className="p-8 text-center text-sm text-muted-foreground">Loading academic years...</div>
      ) : isError ? (
        <Alert type="error" title="Error Loading Years">
          {error?.response?.data?.detail || 'Could not retrieve academic years.'}
        </Alert>
      ) : years.length === 0 ? (
        <div className="p-12 text-center border-2 border-dashed border-border rounded-xl">
          <p className="text-sm font-medium text-foreground">No academic years found.</p>
          <p className="text-xs text-muted-foreground mt-1">Get started by creating your first academic year session.</p>
        </div>
      ) : (
        <div className="overflow-x-auto border border-border rounded-xl bg-background shadow-xs">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              <tr>
                <th className="px-4 py-3">Year Name</th>
                <th className="px-4 py-3">Duration</th>
                <th className="px-4 py-3">Terms</th>
                <th className="px-4 py-3">Classes</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {years.map((year) => (
                <tr key={year.id} className="hover:bg-muted/50 transition">
                  <td className="px-4 py-3 font-semibold text-foreground">{year.name}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    {year.start_date} to {year.end_date}
                  </td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{year.term_count || 0}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{year.class_count || 0}</td>
                  <td className="px-4 py-3">
                    {year.is_active ? (
                      <Badge variant="success">Active Session</Badge>
                    ) : (
                      <Badge variant="default">Inactive</Badge>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right space-x-2">
                    {!year.is_active && (
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => activateMutation.mutate(year.id)}
                        loading={activateMutation.isPending && activateMutation.variables === year.id}
                      >
                        Activate
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-rose-600 hover:text-rose-700 hover:bg-rose-50"
                      onClick={() => handleDelete(year)}
                      loading={deleteMutation.isPending && deleteMutation.variables === year.id}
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

      {/* Create Academic Year Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Create Academic Year">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input
            label="Year Label / Name"
            required
            placeholder="e.g. 2026–2027"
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

          <div className="flex items-center space-x-2 pt-2">
            <input
              type="checkbox"
              id="is_active_cb"
              {...register('is_active')}
              className="h-4 w-4 rounded border-border text-primary focus:ring-ring"
            />
            <label htmlFor="is_active_cb" className="text-sm text-foreground">
              Set as currently active academic year
            </label>
          </div>

          <div className="flex justify-end space-x-3 pt-4 border-t border-border">
            <Button variant="secondary" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={createMutation.isPending}>
              Create Session
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

export default AcademicYearsTab

