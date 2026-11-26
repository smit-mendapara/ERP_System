import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import academicsApi from '../api/academicsApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'
import Modal from '@/components/ui/AppModal'
import RollNumberAssignModal from '../../students/components/RollNumberAssignModal'

import AppSelect from '@/components/ui/AppSelect'
const sectionSchema = z.object({
  name: z.string().min(1, 'Section name is required (e.g. A, B, Blue, Rose)'),
})

export function SectionsTab() {
  const queryClient = useQueryClient()
  const [selectedYearId, setSelectedYearId] = useState('')
  const [selectedClassId, setSelectedClassId] = useState('')
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [feedback, setFeedback] = useState(null)
  const [rollModalSection, setRollModalSection] = useState(null)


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

  // Fetch AcademicClasses for selected year
  const { data: academicClasses = [], isLoading: isLoadingClasses } = useQuery({
    queryKey: ['academicClasses', selectedYearId],
    queryFn: () => academicsApi.getAcademicClasses(selectedYearId),
    enabled: Boolean(selectedYearId),
  })

  // Auto-select first class when classes load
  useEffect(() => {
    if (academicClasses.length > 0) {
      const currentExists = academicClasses.some((c) => c.id === selectedClassId)
      if (!currentExists) {
        setSelectedClassId(academicClasses[0].id)
      }
    } else {
      setSelectedClassId('')
    }
  }, [academicClasses, selectedClassId])

  // Fetch sections for the selected academic class
  const { data: sections = [], isLoading: isLoadingSections } = useQuery({
    queryKey: ['sections', selectedClassId],
    queryFn: () => academicsApi.getSections(selectedClassId),
    enabled: Boolean(selectedClassId),
  })

  const selectedClass = academicClasses.find((c) => c.id === selectedClassId)

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(sectionSchema),
    defaultValues: { name: '' },
  })

  const createMutation = useMutation({
    mutationFn: (data) =>
      academicsApi.createSection({
        academic_class: selectedClassId,
        name: data.name,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sections', selectedClassId] })
      queryClient.invalidateQueries({ queryKey: ['academicClasses', selectedYearId] })
      setIsModalOpen(false)
      reset()
      setFeedback({ type: 'success', message: 'Section created successfully.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        message: err.response?.data?.name?.[0] || err.response?.data?.non_field_errors?.[0] || 'Failed to create section.',
      })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: academicsApi.deleteSection,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sections', selectedClassId] })
      queryClient.invalidateQueries({ queryKey: ['academicClasses', selectedYearId] })
      setFeedback({ type: 'success', message: 'Section removed.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        message: err.response?.data?.detail || 'Failed to delete section.',
      })
    },
  })

  const onSubmit = (values) => {
    setFeedback(null)
    createMutation.mutate(values)
  }

  const handleDelete = (section) => {
    if (window.confirm(`Delete Section '${section.name}'?`)) {
      deleteMutation.mutate(section.id)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-semibold text-foreground">Class Sections</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Configure section divisions (e.g. Section A, B, C) for offered classes.
          </p>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap items-center gap-3">
          <div>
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

          <div>
            <AppSelect
              value={selectedClassId}
              onChange={(e) => setSelectedClassId(e.target.value)}
              disabled={academicClasses.length === 0}
              className="rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground shadow-xs focus:border-primary focus:outline-hidden"
            >
              {academicClasses.length === 0 ? (
                <option value="">No classes in this year</option>
              ) : (
                academicClasses.map((ac) => (
                  <option key={ac.id} value={ac.id}>
                    {ac.class_grade_name}
                  </option>
                ))
              )}
            </AppSelect>
          </div>

          <Button onClick={() => setIsModalOpen(true)} disabled={!selectedClassId}>
            + Add Section
          </Button>
        </div>
      </div>

      {feedback && (
        <Alert type={feedback.type}>
          {feedback.message}
        </Alert>
      )}

      {!selectedClassId ? (
        <div className="p-12 text-center border-2 border-dashed border-border rounded-xl">
          <p className="text-sm font-medium text-foreground">No class selected.</p>
          <p className="text-xs text-muted-foreground mt-1">
            Please add classes to this academic year in the Classes/Grades tab first.
          </p>
        </div>
      ) : isLoadingSections ? (
        <div className="p-8 text-center text-sm text-muted-foreground">Loading sections...</div>
      ) : sections.length === 0 ? (
        <div className="p-12 text-center border-2 border-dashed border-border rounded-xl">
          <p className="text-sm font-medium text-foreground">
            No sections created for {selectedClass?.class_grade_name}.
          </p>
          <p className="text-xs text-muted-foreground mt-1">Click '+ Add Section' to create sections like A, B, C.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
          {sections.map((section) => (
            <div
              key={section.id}
              className="p-4 rounded-xl border border-border bg-background shadow-xs flex items-center justify-between"
            >
              <div>
                <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Section</span>
                <h4 className="text-xl font-bold text-foreground">{section.name}</h4>
                <p className="text-xs text-muted-foreground mt-0.5">{selectedClass?.class_grade_name}</p>
              </div>
              <div className="flex items-center gap-1.5">
                <Button
                  size="sm"
                  variant="secondary"
                  className="text-xs font-semibold"
                  onClick={() => setRollModalSection(section)}
                >
                  Roll Numbers
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  className="text-rose-600 hover:text-rose-700 hover:bg-rose-50"
                  onClick={() => handleDelete(section)}
                  loading={deleteMutation.isPending && deleteMutation.variables === section.id}
                >
                  Delete
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Section Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={`Add Section to ${selectedClass?.class_grade_name}`}
      >
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input
            label="Section Identifier / Name"
            required
            placeholder="e.g. A, B, C, Rose, Lotus"
            helperText="Section code or division name"
            {...register('name')}
            error={errors.name?.message}
          />

          <div className="flex justify-end space-x-3 pt-4 border-t border-border">
            <Button variant="secondary" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={createMutation.isPending}>
              Create Section
            </Button>
          </div>
        </form>
      </Modal>

      {rollModalSection && (
        <RollNumberAssignModal
          isOpen={Boolean(rollModalSection)}
          onClose={() => setRollModalSection(null)}
          academicYearId={selectedYearId}
          academicClassId={selectedClassId}
          sectionId={rollModalSection.id}
          yearName={years.find((y) => y.id === selectedYearId)?.name}
          className={selectedClass?.class_grade_name}
          sectionName={rollModalSection.name}
        />
      )}
    </div>
  )
}

export default SectionsTab

