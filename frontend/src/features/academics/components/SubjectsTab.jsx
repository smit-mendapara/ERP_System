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
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
// Zod schemas
const subjectSchema = z.object({
  name: z.string().min(1, 'Subject name is required (e.g. Mathematics, English)'),
  code: z.string().min(1, 'Subject code is required (e.g. MATH, ENG)').max(32, 'Max 32 characters'),
  description: z.string().optional(),
  is_active: z.boolean().default(true),
})

const allocationSchema = z.object({
  subject: z.string().min(1, 'Please select a subject from the catalogue'),
  subject_type: z.enum(['CORE', 'ELECTIVE']),
  display_order: z.coerce.number().min(0, 'Must be positive').default(10),
})

export function SubjectsTab() {
  const queryClient = useQueryClient()
  const [subView, setSubView] = useState('catalogue') // 'catalogue' | 'allocations'
  const [feedback, setFeedback] = useState(null)

  // ----------------------------------------------------------------------
  // VIEW 1: SUBJECT CATALOGUE STATE & QUERIES
  // ----------------------------------------------------------------------
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('all') // 'all' | 'active' | 'inactive'
  const [isAddSubjectModalOpen, setIsAddSubjectModalOpen] = useState(false)
  const [editingSubject, setEditingSubject] = useState(null)

  const { data: subjects = [], isLoading: isLoadingSubjects } = useQuery({
    queryKey: ['subjects', searchTerm, statusFilter],
    queryFn: () => {
      const params = {}
      if (searchTerm.trim()) params.search = searchTerm.trim()
      if (statusFilter === 'active') params.is_active = true
      if (statusFilter === 'inactive') params.is_active = false
      return academicsApi.getSubjects(params)
    },
  })

  // Subject Form
  const {
    register: registerSubject,
    handleSubmit: handleSubmitSubject,
    reset: resetSubjectForm,
    setValue: setSubjectValue,
    formState: { errors: subjectErrors, isSubmitting: isSubmittingSubject },
  } = useForm({
    resolver: zodResolver(subjectSchema),
    defaultValues: {
      name: '',
      code: '',
      description: '',
      is_active: true,
    },
  })

  const openAddSubjectModal = () => {
    resetSubjectForm({ name: '', code: '', description: '', is_active: true })
    setEditingSubject(null)
    setIsAddSubjectModalOpen(true)
  }

  const openEditSubjectModal = (subject) => {
    setEditingSubject(subject)
    setSubjectValue('name', subject.name)
    setSubjectValue('code', subject.code)
    setSubjectValue('description', subject.description || '')
    setSubjectValue('is_active', subject.is_active)
    setIsAddSubjectModalOpen(true)
  }

  const saveSubjectMutation = useMutation({
    mutationFn: (data) => {
      if (editingSubject) {
        return academicsApi.updateSubject(editingSubject.id, data)
      }
      return academicsApi.createSubject(data)
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      queryClient.invalidateQueries({ queryKey: ['classSubjects'] })
      setIsAddSubjectModalOpen(false)
      resetSubjectForm()
      setFeedback({
        type: 'success',
        message: editingSubject
          ? `Subject '${data.name}' successfully updated.`
          : `Subject '${data.name}' (${data.code}) successfully added to catalogue.`,
      })
    },
    onError: (err) => {
      const detail =
        err.response?.data?.name?.[0] ||
        err.response?.data?.code?.[0] ||
        err.response?.data?.detail ||
        'Failed to save subject. Please verify unique code and name.'
      setFeedback({ type: 'danger', message: detail })
    },
  })

  const toggleSubjectActiveMutation = useMutation({
    mutationFn: (id) => academicsApi.toggleSubjectActive(id),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      queryClient.invalidateQueries({ queryKey: ['classSubjects'] })
      setFeedback({
        type: 'success',
        message: `Subject '${data.name}' is now ${data.is_active ? 'Active' : 'Inactive'}.`,
      })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to update subject status.',
      })
    },
  })

  const deleteSubjectMutation = useMutation({
    mutationFn: (id) => academicsApi.deleteSubject(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      setFeedback({ type: 'success', message: 'Subject removed from catalogue.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message:
          err.response?.data?.detail ||
          'Cannot delete this subject because it is referenced in class curriculum offerings.',
      })
    },
  })

  // ----------------------------------------------------------------------
  // VIEW 2: CLASS-SUBJECT ALLOCATIONS STATE & QUERIES
  // ----------------------------------------------------------------------
  const [selectedYearId, setSelectedYearId] = useState('')
  const [selectedClassId, setSelectedClassId] = useState('')
  const [typeFilter, setTypeFilter] = useState('ALL') // 'ALL' | 'CORE' | 'ELECTIVE'
  const [isAllocateModalOpen, setIsAllocateModalOpen] = useState(false)
  const [editingAllocation, setEditingAllocation] = useState(null)

  // Fetch Academic Years
  const { data: years = [] } = useQuery({
    queryKey: ['academicYears'],
    queryFn: academicsApi.getAcademicYears,
  })

  // Auto-select active year
  useEffect(() => {
    if (!selectedYearId && years.length > 0) {
      const active = years.find((y) => y.is_active) || years[0]
      setSelectedYearId(active.id)
    }
  }, [years, selectedYearId])

  // Fetch Academic Classes for selected year
  const { data: academicClasses = [], isLoading: isLoadingClasses } = useQuery({
    queryKey: ['academicClasses', selectedYearId],
    queryFn: () => academicsApi.getAcademicClasses(selectedYearId),
    enabled: Boolean(selectedYearId),
  })

  // Auto-select first class when classes load
  useEffect(() => {
    if (academicClasses.length > 0) {
      const exists = academicClasses.some((c) => c.id === selectedClassId)
      if (!exists) {
        setSelectedClassId(academicClasses[0].id)
      }
    } else {
      setSelectedClassId('')
    }
  }, [academicClasses, selectedClassId])

  // Fetch ClassSubjects for selected academic class
  const { data: classSubjects = [], isLoading: isLoadingAllocations } = useQuery({
    queryKey: ['classSubjects', selectedClassId, typeFilter],
    queryFn: () => {
      const params = { academic_class: selectedClassId }
      if (typeFilter !== 'ALL') params.subject_type = typeFilter
      return academicsApi.getClassSubjects(params)
    },
    enabled: Boolean(selectedClassId),
  })

  // Allocation Form
  const {
    register: registerAllocation,
    handleSubmit: handleSubmitAllocation,
    reset: resetAllocationForm,
    setValue: setAllocationValue,
    formState: { errors: allocationErrors, isSubmitting: isSubmittingAllocation },
  } = useForm({
    resolver: zodResolver(allocationSchema),
    defaultValues: {
      subject: '',
      subject_type: 'CORE',
      display_order: 10,
    },
  })

  const openAllocateModal = () => {
    setEditingAllocation(null)
    const nextOrder = (classSubjects.length + 1) * 10
    resetAllocationForm({
      subject: '',
      subject_type: 'CORE',
      display_order: nextOrder,
    })
    setIsAllocateModalOpen(true)
  }

  const openEditAllocationModal = (alloc) => {
    setEditingAllocation(alloc)
    setAllocationValue('subject', alloc.subject)
    setAllocationValue('subject_type', alloc.subject_type)
    setAllocationValue('display_order', alloc.display_order)
    setIsAllocateModalOpen(true)
  }

  const saveAllocationMutation = useMutation({
    mutationFn: (data) => {
      if (editingAllocation) {
        return academicsApi.updateClassSubject(editingAllocation.id, {
          subject_type: data.subject_type,
          display_order: data.display_order,
        })
      }
      return academicsApi.createClassSubject({
        academic_class: selectedClassId,
        subject: data.subject,
        subject_type: data.subject_type,
        display_order: data.display_order,
      })
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['classSubjects'] })
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      setIsAllocateModalOpen(false)
      resetAllocationForm()
      setFeedback({
        type: 'success',
        message: editingAllocation
          ? `Allocation for '${data.subject_name}' updated.`
          : `Subject '${data.subject_name}' allocated to class as ${data.subject_type_display}.`,
      })
    },
    onError: (err) => {
      const detail =
        err.response?.data?.subject?.[0] ||
        err.response?.data?.detail ||
        'Failed to allocate subject. Please check if it is already allocated.'
      setFeedback({ type: 'danger', message: detail })
    },
  })

  const toggleAllocationActiveMutation = useMutation({
    mutationFn: (id) => academicsApi.toggleClassSubjectActive(id),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['classSubjects'] })
      setFeedback({
        type: 'success',
        message: `Allocation for '${data.subject_name}' is now ${data.is_active ? 'Active' : 'Inactive'}.`,
      })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to update allocation status.',
      })
    },
  })

  const deleteAllocationMutation = useMutation({
    mutationFn: (id) => academicsApi.deleteClassSubject(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['classSubjects'] })
      queryClient.invalidateQueries({ queryKey: ['subjects'] })
      setFeedback({ type: 'success', message: 'Subject removed from class curriculum.' })
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message:
          err.response?.data?.detail ||
          'Cannot remove subject allocation because it has related student or exam records.',
      })
    },
  })

  const selectedClass = academicClasses.find((c) => c.id === selectedClassId)
  const allocatedSubjectIds = new Set(classSubjects.map((cs) => cs.subject))
  const activeCatalogueSubjects = subjects.filter((s) => s.is_active)

  const coreCount = classSubjects.filter((cs) => cs.subject_type === 'CORE').length
  const electiveCount = classSubjects.filter((cs) => cs.subject_type === 'ELECTIVE').length

  return (
    <div className="space-y-6">
      {/* Feedback Banner */}
      {feedback && (
        <Alert variant={feedback.type} onClose={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {/* Sub-View Navigation Tabs */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border">
        <div className="inline-flex rounded-xl bg-muted p-1">
          <button
            type="button"
            onClick={() => {
              setSubView('catalogue')
              setFeedback(null)
            }}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition ${
              subView === 'catalogue'
                ? 'bg-background text-primary shadow-xs'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            Subject Catalogue ({subjects.length})
          </button>
          <button
            type="button"
            onClick={() => {
              setSubView('allocations')
              setFeedback(null)
            }}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition ${
              subView === 'allocations'
                ? 'bg-background text-primary shadow-xs'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            Class Allocations
          </button>
        </div>

        <div>
          {subView === 'catalogue' ? (
            <Button variant="primary" onClick={openAddSubjectModal}>
              + Add Subject to Catalogue
            </Button>
          ) : (
            <Button
              variant="primary"
              onClick={openAllocateModal}
              disabled={!selectedClassId || academicClasses.length === 0}
            >
              + Allocate Subject to Class
            </Button>
          )}
        </div>
      </div>

      {/* =================================================================== */}
      {/* SUB-VIEW 1: REUSABLE SUBJECT CATALOGUE                              */}
      {/* =================================================================== */}
      {subView === 'catalogue' && (
        <div className="space-y-4">
          {/* Search and Filters */}
          <div className="flex flex-col sm:flex-row items-center gap-3">
            <div className="w-full sm:w-72">
              <input
                type="text"
                placeholder="Search by name or code..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring focus:border-primary"
              />
            </div>
            <div className="flex items-center gap-2 w-full sm:w-auto">
              <span className="text-xs text-muted-foreground font-medium">Status:</span>
              <AppSelect
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
              >
                <option value="all">All Subjects</option>
                <option value="active">Active Only</option>
                <option value="inactive">Inactive Only</option>
              </AppSelect>
            </div>
          </div>

          {/* Table */}
          {isLoadingSubjects ? (
            <div className="py-12 text-center text-sm text-muted-foreground">Loading subject catalogue...</div>
          ) : subjects.length === 0 ? (
            <div className="py-12 text-center border-2 border-dashed border-border rounded-xl">
              <div className="h-12 w-12 bg-primary/10 text-primary rounded-xl mx-auto flex items-center justify-center font-bold text-lg mb-3">
                📚
              </div>
              <p className="text-sm font-semibold text-foreground">No subjects found</p>
              <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto">
                {searchTerm
                  ? 'No subjects match your search criteria. Try a different query.'
                  : 'Start by creating standard subjects like Mathematics, English, or Science.'}
              </p>
              <div className="mt-4">
                <Button variant="secondary" onClick={openAddSubjectModal}>
                  Create First Subject
                </Button>
              </div>
            </div>
          ) : (
            <div className="overflow-x-auto border border-border rounded-xl">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-muted/50 text-foreground">
                  <tr>
                    <th className="px-4 py-3 text-left font-semibold">Subject Name</th>
                    <th className="px-4 py-3 text-left font-semibold">Code</th>
                    <th className="px-4 py-3 text-left font-semibold">Description</th>
                    <th className="px-4 py-3 text-center font-semibold">Allocated Classes</th>
                    <th className="px-4 py-3 text-center font-semibold">Status</th>
                    <th className="px-4 py-3 text-right font-semibold">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-background">
                  {subjects.map((sub) => (
                    <tr key={sub.id} className="hover:bg-muted/50 transition-colors">
                      <td className="px-4 py-3 font-semibold text-foreground">{sub.name}</td>
                      <td className="px-4 py-3">
                        <span className="font-mono text-xs font-semibold px-2.5 py-1 rounded bg-muted text-foreground border border-border">
                          {sub.code}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-muted-foreground max-w-xs truncate">
                        {sub.description || '—'}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span className="text-xs px-2 py-0.5 rounded-full bg-primary/10 text-primary font-semibold border border-primary/30">
                          {sub.allocation_count} class{sub.allocation_count === 1 ? '' : 'es'}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-center">
                        <Badge variant={sub.is_active ? 'success' : 'neutral'}>
                          {sub.is_active ? 'Active' : 'Inactive'}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <button
                          type="button"
                          onClick={() => openEditSubjectModal(sub)}
                          className="text-xs font-semibold text-primary hover:text-primary"
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => toggleSubjectActiveMutation.mutate(sub.id)}
                          className="text-xs font-semibold text-muted-foreground hover:text-foreground"
                        >
                          {sub.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            if (
                              window.confirm(
                                `Are you sure you want to delete '${sub.name}' from the catalogue?`
                              )
                            ) {
                              deleteSubjectMutation.mutate(sub.id)
                            }
                          }}
                          className="text-xs font-semibold text-destructive hover:text-red-800"
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* =================================================================== */}
      {/* SUB-VIEW 2: CLASS-SUBJECT ALLOCATIONS                               */}
      {/* =================================================================== */}
      {subView === 'allocations' && (
        <div className="space-y-6">
          {/* Year and Class Selectors Header */}
          <div className="p-4 bg-muted/50 rounded-xl border border-border flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex flex-wrap items-center gap-4">
              <div>
                <label className="block text-xs font-bold text-muted-foreground uppercase tracking-wide mb-1">
                  1. Academic Year
                </label>
                <AppSelect
                  value={selectedYearId}
                  onChange={(e) => setSelectedYearId(e.target.value)}
                  className="px-3 py-2 text-sm rounded-lg border border-border bg-background font-medium focus:ring-2 focus:ring-ring"
                >
                  {years.map((y) => (
                    <option key={y.id} value={y.id}>
                      {y.name} {y.is_active ? '★ (Active)' : ''}
                    </option>
                  ))}
                </AppSelect>
              </div>

              <div>
                <label className="block text-xs font-bold text-muted-foreground uppercase tracking-wide mb-1">
                  2. Academic Class
                </label>
                <AppSelect
                  value={selectedClassId}
                  onChange={(e) => setSelectedClassId(e.target.value)}
                  disabled={isLoadingClasses || academicClasses.length === 0}
                  className="px-3 py-2 text-sm rounded-lg border border-border bg-background font-medium focus:ring-2 focus:ring-ring disabled:opacity-50"
                >
                  {academicClasses.length === 0 ? (
                    <option value="">No classes offered in this year</option>
                  ) : (
                    academicClasses.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.class_grade_name}
                      </option>
                    ))
                  )}
                </AppSelect>
              </div>

              <div>
                <label className="block text-xs font-bold text-muted-foreground uppercase tracking-wide mb-1">
                  Filter by Type
                </label>
                <AppSelect
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="px-3 py-2 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-ring"
                >
                  <option value="ALL">All Types ({classSubjects.length})</option>
                  <option value="CORE">Compulsory / Core ({coreCount})</option>
                  <option value="ELECTIVE">Elective / Optional ({electiveCount})</option>
                </AppSelect>
              </div>
            </div>

            {/* Summary badges */}
            {selectedClass && (
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-primary/10 text-primary border border-primary/30">
                  {coreCount} Core
                </span>
                <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-primary/10 text-primary border border-primary/30">
                  {electiveCount} Elective
                </span>
              </div>
            )}
          </div>

          {/* Allocation Table */}
          {academicClasses.length === 0 ? (
            <div className="py-12 text-center border-2 border-dashed border-border rounded-xl">
              <p className="text-sm font-semibold text-foreground">No classes in selected academic year</p>
              <p className="text-xs text-muted-foreground mt-1">
                Offer classes under tab <b>3. Classes / Grades</b> first before allocating subjects.
              </p>
            </div>
          ) : isLoadingAllocations ? (
            <div className="py-12 text-center text-sm text-muted-foreground">Loading class curriculum...</div>
          ) : classSubjects.length === 0 ? (
            <div className="py-12 text-center border-2 border-dashed border-border rounded-xl">
              <div className="h-12 w-12 bg-primary/10 text-primary rounded-xl mx-auto flex items-center justify-center font-bold text-lg mb-3">
                📖
              </div>
              <p className="text-sm font-semibold text-foreground">
                No subjects allocated to {selectedClass?.class_grade_name}
              </p>
              <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto">
                Allocate subjects from your catalogue as either Compulsory/Core or Elective/Optional.
              </p>
              <div className="mt-4">
                <Button variant="primary" onClick={openAllocateModal}>
                  Allocate Subject to {selectedClass?.class_grade_name}
                </Button>
              </div>
            </div>
          ) : (
            <div className="overflow-x-auto border border-border rounded-xl">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-muted/50 text-foreground">
                  <tr>
                    <th className="px-4 py-3 text-left font-semibold">Subject</th>
                    <th className="px-4 py-3 text-left font-semibold">Code</th>
                    <th className="px-4 py-3 text-center font-semibold">Classification</th>
                    <th className="px-4 py-3 text-center font-semibold">Display Order</th>
                    <th className="px-4 py-3 text-center font-semibold">Status</th>
                    <th className="px-4 py-3 text-right font-semibold">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-background">
                  {classSubjects.map((alloc) => (
                    <tr key={alloc.id} className="hover:bg-muted/50 transition-colors">
                      <td className="px-4 py-3 font-semibold text-foreground">
                        {alloc.subject_name}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-muted-foreground">
                        {alloc.subject_code}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span
                          className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                            alloc.subject_type === 'CORE'
                              ? 'bg-primary/10 text-primary border border-primary/30'
                              : 'bg-primary/10 text-primary border border-primary/30'
                          }`}
                        >
                          {alloc.subject_type === 'CORE' ? 'Compulsory / Core' : 'Elective / Optional'}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-center font-mono text-xs text-muted-foreground">
                        {alloc.display_order}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <Badge variant={alloc.is_active ? 'success' : 'neutral'}>
                          {alloc.is_active ? 'Active' : 'Inactive'}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <button
                          type="button"
                          onClick={() => openEditAllocationModal(alloc)}
                          className="text-xs font-semibold text-primary hover:text-primary"
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => toggleAllocationActiveMutation.mutate(alloc.id)}
                          className="text-xs font-semibold text-muted-foreground hover:text-foreground"
                        >
                          {alloc.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            if (
                              window.confirm(
                                `Remove '${alloc.subject_name}' from ${selectedClass?.class_grade_name}?`
                              )
                            ) {
                              deleteAllocationMutation.mutate(alloc.id)
                            }
                          }}
                          className="text-xs font-semibold text-destructive hover:text-red-800"
                        >
                          Remove
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* =================================================================== */}
      {/* MODAL 1: ADD / EDIT SUBJECT IN CATALOGUE                            */}
      {/* =================================================================== */}
      <Modal
        isOpen={isAddSubjectModalOpen}
        onClose={() => setIsAddSubjectModalOpen(false)}
        title={editingSubject ? 'Edit Catalogue Subject' : 'Add Subject to Catalogue'}
      >
        <form onSubmit={handleSubmitSubject((data) => saveSubjectMutation.mutate(data))} className="space-y-4">
          <Input
            label="Subject Name"
            placeholder="e.g. Mathematics, English Language, Physics"
            error={subjectErrors.name?.message}
            {...registerSubject('name')}
          />

          <Input
            label="Subject Code"
            placeholder="e.g. MATH, ENG, PHY101"
            helpText="Unique uppercase identifier for report cards and schedules."
            error={subjectErrors.code?.message}
            {...registerSubject('code')}
          />

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">
              Description (Optional)
            </label>
            <textarea
              rows={2}
              placeholder="Brief syllabus outline or subject notes..."
              className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
              {...registerSubject('description')}
            />
          </div>

          <div className="flex items-center space-x-2 pt-2">
            <input
              type="checkbox"
              id="subject_is_active"
              className="h-4 w-4 rounded border-border text-primary focus:ring-ring"
              {...registerSubject('is_active')}
            />
            <label htmlFor="subject_is_active" className="text-sm font-medium text-foreground">
              Active in Catalogue
            </label>
          </div>

          <div className="pt-4 flex justify-end space-x-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setIsAddSubjectModalOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" disabled={isSubmittingSubject}>
              {editingSubject ? 'Update Subject' : 'Save to Catalogue'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* =================================================================== */}
      {/* MODAL 2: ALLOCATE / EDIT SUBJECT ALLOCATION                         */}
      {/* =================================================================== */}
      <Modal
        isOpen={isAllocateModalOpen}
        onClose={() => setIsAllocateModalOpen(false)}
        title={
          editingAllocation
            ? `Edit Allocation: ${editingAllocation.subject_name}`
            : `Allocate Subject to ${selectedClass?.class_grade_name}`
        }
      >
        <form onSubmit={handleSubmitAllocation((data) => saveAllocationMutation.mutate(data))} className="space-y-4">
          {!editingAllocation ? (
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">
                Select Subject from Catalogue
              </label>
              <AppSelect
                className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                {...registerAllocation('subject')}
              >
                <option value="">-- Choose Subject --</option>
                {activeCatalogueSubjects.map((sub) => {
                  const alreadyAllocated = allocatedSubjectIds.has(sub.id)
                  return (
                    <option key={sub.id} value={sub.id} disabled={alreadyAllocated}>
                      {sub.name} ({sub.code}) {alreadyAllocated ? '— (Already Allocated)' : ''}
                    </option>
                  )
                })}
              </AppSelect>
              {allocationErrors.subject && (
                <p className="mt-1 text-xs text-destructive">{allocationErrors.subject.message}</p>
              )}
            </div>
          ) : (
            <div className="p-3 bg-muted/50 rounded-lg text-sm">
              <span className="text-muted-foreground">Subject: </span>
              <span className="font-semibold text-foreground">{editingAllocation.subject_name} ({editingAllocation.subject_code})</span>
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">
              Subject Classification
            </label>
            <div className="grid grid-cols-2 gap-3 mt-1">
              <label className="flex items-center p-3 border rounded-xl cursor-pointer hover:bg-muted/50 transition border-border">
                <input
                  type="radio"
                  value="CORE"
                  className="h-4 w-4 text-primary focus:ring-ring"
                  {...registerAllocation('subject_type')}
                />
                <div className="ml-2.5">
                  <span className="block text-sm font-semibold text-foreground">Compulsory / Core</span>
                  <span className="block text-xs text-muted-foreground">Mandatory for all students</span>
                </div>
              </label>

              <label className="flex items-center p-3 border rounded-xl cursor-pointer hover:bg-muted/50 transition border-border">
                <input
                  type="radio"
                  value="ELECTIVE"
                  className="h-4 w-4 text-primary focus:ring-emerald-500"
                  {...registerAllocation('subject_type')}
                />
                <div className="ml-2.5">
                  <span className="block text-sm font-semibold text-foreground">Elective / Optional</span>
                  <span className="block text-xs text-muted-foreground">Selective subject choice</span>
                </div>
              </label>
            </div>
            {allocationErrors.subject_type && (
              <p className="mt-1 text-xs text-destructive">{allocationErrors.subject_type.message}</p>
            )}
          </div>

          <Input
            label="Display Order"
            type="number"
            helpText="Sequencing order in report cards and schedules (e.g. 10, 20, 30)."
            error={allocationErrors.display_order?.message}
            {...registerAllocation('display_order')}
          />

          <div className="pt-4 flex justify-end space-x-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setIsAllocateModalOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" disabled={isSubmittingAllocation}>
              {editingAllocation ? 'Update Allocation' : 'Allocate Subject'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

export default SubjectsTab

