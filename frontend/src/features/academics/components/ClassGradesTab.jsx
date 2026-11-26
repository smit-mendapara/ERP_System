import React, { useState, useEffect } from 'react'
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

import AppSelect from '@/components/ui/AppSelect'
// Class creation requires ONLY class/grade name!
const gradeSchema = z.object({
  name: z.string().min(1, 'Class/Grade name is required (e.g. Nursery, LKG, Class 1, Class 12)'),
  display_order: z.coerce.number().optional(),
})

export function ClassGradesTab() {
  const queryClient = useQueryClient()
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [selectedYearId, setSelectedYearId] = useState('')
  const [selectedGradeToAdd, setSelectedGradeToAdd] = useState('')
  const [feedback, setFeedback] = useState(null)

  // Fetch Academic Years
  const { data: years = [] } = useQuery({
    queryKey: ['academicYears'],
    queryFn: academicsApi.getAcademicYears,
  })

  // Auto-select active academic year
  useEffect(() => {
    if (!selectedYearId && years.length > 0) {
      const activeYear = years.find((y) => y.is_active) || years[0]
      setSelectedYearId(activeYear.id)
    }
  }, [years, selectedYearId])

  // Fetch Reusable ClassGrades
  const { data: classGrades = [], isLoading: isLoadingGrades } = useQuery({
    queryKey: ['classGrades'],
    queryFn: () => academicsApi.getClassGrades(),
  })

  // Fetch AcademicClasses for selected year
  const { data: academicClasses = [], isLoading: isLoadingAcademicClasses } = useQuery({
    queryKey: ['academicClasses', selectedYearId],
    queryFn: () => academicsApi.getAcademicClasses(selectedYearId),
    enabled: Boolean(selectedYearId),
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(gradeSchema),
    defaultValues: {
      name: '',
      display_order: '',
    },
  })

  // Mutation to create reusable ClassGrade
  const createGradeMutation = useMutation({
    mutationFn: academicsApi.createClassGrade,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['classGrades'] })
      setIsModalOpen(false)
      reset()
      setFeedback({ type: 'success', message: 'Class/Grade definition created successfully.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        message: err.response?.data?.name?.[0] || err.response?.data?.detail || 'Failed to create class grade.',
      })
    },
  })

  // Mutation to offer ClassGrade in AcademicYear (create AcademicClass)
  const addClassToYearMutation = useMutation({
    mutationFn: () =>
      academicsApi.createAcademicClass({
        academic_year: selectedYearId,
        class_grade: selectedGradeToAdd,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academicClasses', selectedYearId] })
      setSelectedGradeToAdd('')
      setFeedback({ type: 'success', message: 'Class added to academic year offering.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        message: err.response?.data?.non_field_errors?.[0] || err.response?.data?.detail || 'Class already added to this year.',
      })
    },
  })

  // Mutation to remove AcademicClass
  const removeAcademicClassMutation = useMutation({
    mutationFn: academicsApi.deleteAcademicClass,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['academicClasses', selectedYearId] })
      setFeedback({ type: 'success', message: 'Class offering removed from year.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        message: err.response?.data?.detail || 'Cannot remove class with active sections.',
      })
    },
  })

  // Mutation to delete reusable ClassGrade
  const deleteClassGradeMutation = useMutation({
    mutationFn: academicsApi.deleteClassGrade,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['classGrades'] })
      setFeedback({ type: 'success', message: 'Class definition deleted.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        message: err.response?.data?.detail || 'Cannot delete class that is offered in academic years.',
      })
    },
  })

  const onSubmit = (values) => {
    setFeedback(null)
    const payload = {
      name: values.name,
      ...(values.display_order ? { display_order: Number(values.display_order) } : {}),
    }
    createGradeMutation.mutate(payload)
  }

  // Calculate available grades not yet added to current year
  const offeredGradeIds = new Set(academicClasses.map((ac) => ac.class_grade))
  const availableGradesToAdd = classGrades.filter((g) => g.is_active && !offeredGradeIds.has(g.id))

  return (
    <div className="space-y-8">
      {feedback && (
        <Alert type={feedback.type}>
          {feedback.message}
        </Alert>
      )}

      {/* SECTION 1: Class Offerings in Selected Academic Year */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-foreground">Academic Year Class Offerings</h3>
            <p className="text-xs text-muted-foreground mt-0.5">
              Classes actively running in the selected academic year session.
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
          </div>
        </div>

        {/* Add Grade to Year Controls */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 p-4 rounded-xl bg-primary/10/50 border border-primary/30">
          <div className="flex-1">
            <label className="block text-xs font-semibold text-primary mb-1">
              Add Existing Class to Selected Year
            </label>
            <AppSelect
              value={selectedGradeToAdd}
              onChange={(e) => setSelectedGradeToAdd(e.target.value)}
              disabled={availableGradesToAdd.length === 0}
              className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground shadow-xs focus:border-primary focus:outline-hidden"
            >
              <option value="">
                {availableGradesToAdd.length === 0 ? '-- All available grades are already added --' : '-- Choose Grade to Add --'}
              </option>
              {availableGradesToAdd.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </AppSelect>
          </div>
          <div className="sm:self-end">
            <Button
              onClick={() => addClassToYearMutation.mutate()}
              disabled={!selectedGradeToAdd}
              loading={addClassToYearMutation.isPending}
            >
              Add to Year
            </Button>
          </div>
        </div>

        {/* List of Academic Classes in Year */}
        {isLoadingAcademicClasses ? (
          <div className="p-8 text-center text-sm text-muted-foreground">Loading academic classes...</div>
        ) : academicClasses.length === 0 ? (
          <div className="p-8 text-center border-2 border-dashed border-border rounded-xl">
            <p className="text-sm font-medium text-foreground">No classes assigned to this academic year yet.</p>
            <p className="text-xs text-muted-foreground mt-1">Select an existing grade from the dropdown above to offer it.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {academicClasses.map((ac) => (
              <div
                key={ac.id}
                className="p-4 rounded-xl border border-border bg-background shadow-xs flex flex-col justify-between hover:border-border transition"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <h4 className="font-bold text-foreground text-base">{ac.class_grade_name}</h4>
                    <Badge variant="primary">{ac.sections?.length || 0} Sections</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">{ac.academic_year_name}</p>
                </div>
                <div className="mt-4 pt-3 border-t border-border flex justify-end">
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-xs text-rose-600 hover:text-rose-700 hover:bg-rose-50"
                    onClick={() => {
                      if (window.confirm(`Remove '${ac.class_grade_name}' from this academic year?`)) {
                        removeAcademicClassMutation.mutate(ac.id)
                      }
                    }}
                    loading={removeAcademicClassMutation.isPending && removeAcademicClassMutation.variables === ac.id}
                  >
                    Remove from Year
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <hr className="border-border my-8" />

      {/* SECTION 2: Master Reusable Class / Grade Definitions */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-foreground">Master Class / Grade Definitions</h3>
            <p className="text-xs text-muted-foreground mt-0.5">
              Standard class names used by the school (e.g. Nursery, LKG, UKG, Class 1 to Class 12).
            </p>
          </div>
          <Button onClick={() => setIsModalOpen(true)} variant="secondary">
            + Define New Grade Name
          </Button>
        </div>

        {isLoadingGrades ? (
          <div className="p-8 text-center text-sm text-muted-foreground">Loading master definitions...</div>
        ) : classGrades.length === 0 ? (
          <div className="p-8 text-center border-2 border-dashed border-border rounded-xl">
            <p className="text-sm font-medium text-foreground">No master class definitions created.</p>
            <p className="text-xs text-muted-foreground mt-1">Define grade names like Nursery, KG, Class 1, etc.</p>
          </div>
        ) : (
          <div className="overflow-x-auto border border-border rounded-xl bg-background shadow-xs">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                <tr>
                  <th className="px-4 py-3">Order</th>
                  <th className="px-4 py-3">Grade Name</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {classGrades.map((grade) => (
                  <tr key={grade.id} className="hover:bg-muted/50 transition">
                    <td className="px-4 py-3 font-mono text-xs text-muted-foreground">{grade.display_order}</td>
                    <td className="px-4 py-3 font-semibold text-foreground">{grade.name}</td>
                    <td className="px-4 py-3">
                      <Badge variant={grade.is_active ? 'success' : 'default'}>
                        {grade.is_active ? 'Active' : 'Disabled'}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <Button
                        size="sm"
                        variant="ghost"
                        className="text-rose-600 hover:text-rose-700 hover:bg-rose-50"
                        onClick={() => {
                          if (window.confirm(`Delete master definition '${grade.name}'?`)) {
                            deleteClassGradeMutation.mutate(grade.id)
                          }
                        }}
                        loading={deleteClassGradeMutation.isPending && deleteClassGradeMutation.variables === grade.id}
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
      </div>

      {/* Create Class / Grade Definition Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Define New Class / Grade">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input
            label="Class / Grade Name"
            required
            placeholder="e.g. Nursery, UKG, Class 1, Class 10, Grade 12"
            helperText="Only the Class/Grade name is required. No academic level or category needed."
            {...register('name')}
            error={errors.name?.message}
          />

          <Input
            label="Display Sequence Order (Optional)"
            type="number"
            placeholder="Auto-calculated if left blank"
            {...register('display_order')}
            error={errors.display_order?.message}
          />

          <div className="flex justify-end space-x-3 pt-4 border-t border-border">
            <Button variant="secondary" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={createGradeMutation.isPending}>
              Create Grade
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

export default ClassGradesTab

