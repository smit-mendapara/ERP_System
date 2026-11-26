import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useQuery, useMutation } from '@tanstack/react-query'
import studentsApi from '../api/studentsApi'
import academicsApi from '../../academics/api/academicsApi'
import guardiansApi from '../../guardians/api/guardiansApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'
import StudentOnboardingLinksModal from '../components/StudentOnboardingLinksModal'

import AppSelect from '@/components/ui/AppSelect'
const studentCreateSchema = z.object({
  first_name: z.string().min(1, 'First name is required'),
  middle_name: z.string().optional(),
  last_name: z.string().min(1, 'Last name is required'),
  date_of_birth: z.string().min(1, 'Date of birth is required'),
  gender: z.enum(['MALE', 'FEMALE', 'OTHER', 'NOT_SPECIFIED']),
  blood_group: z.enum(['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'UNKNOWN']).optional(),
  email: z.string().email('Invalid email address').optional().or(z.literal('')),
  mobile_number: z.string().optional(),
  address_line1: z.string().optional(),
  address_line2: z.string().optional(),
  city: z.string().optional(),
  state: z.string().optional(),
  postal_code: z.string().optional(),
  // Initial Enrolment Fields
  include_enrolment: z.boolean().default(true),
  academic_year: z.string().min(1, 'Academic Year is required'),
  academic_class: z.string().min(1, 'Academic Class is required'),
  section: z.string().min(1, 'Section is required'),
})

export function StudentCreatePage() {
  const navigate = useNavigate()
  const [errorMessage, setErrorMessage] = useState(null)
  const [createdStudentData, setCreatedStudentData] = useState(null)
  const [onboardingModalOpen, setOnboardingModalOpen] = useState(false)

  // Family & Guardian Workflow State ('NEW' | 'EXISTING')
  const [familyWorkflow, setFamilyWorkflow] = useState('NEW')
  const [familyLabel, setFamilyLabel] = useState('')
  const [primaryGuardianIndex, setPrimaryGuardianIndex] = useState(0)
  const [guardians, setGuardians] = useState([
    {
      full_name: '',
      mobile_number: '',
      email: '',
      occupation: '',
      address: '',
      relationship_type: 'FATHER',
    },
  ])

  // Option B: Existing Family Search State
  const [familySearchTerm, setFamilySearchTerm] = useState('')
  const [selectedFamily, setSelectedFamily] = useState(null)
  const [selectedGuardiansMap, setSelectedGuardiansMap] = useState({})

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(studentCreateSchema),
    defaultValues: {
      first_name: '',
      middle_name: '',
      last_name: '',
      date_of_birth: '',
      gender: 'NOT_SPECIFIED',
      blood_group: 'UNKNOWN',
      email: '',
      mobile_number: '',
      address_line1: '',
      address_line2: '',
      city: '',
      state: '',
      postal_code: '',
      include_enrolment: true,
      academic_year: '',
      academic_class: '',
      section: '',
    },
  })

  const watchIncludeEnrolment = watch('include_enrolment')
  const watchYearId = watch('academic_year')
  const watchClassId = watch('academic_class')

  // Fetch Academic Years
  const { data: years = [] } = useQuery({
    queryKey: ['academicYears'],
    queryFn: academicsApi.getAcademicYears,
  })

  // Auto-set active year when years load
  useEffect(() => {
    if (!watchYearId && years.length > 0) {
      const activeYear = years.find((y) => y.is_active) || years[0]
      setValue('academic_year', activeYear.id)
    }
  }, [years, watchYearId, setValue])

  // Fetch Academic Classes for selected year
  const { data: academicClasses = [] } = useQuery({
    queryKey: ['academicClasses', watchYearId],
    queryFn: () => academicsApi.getAcademicClasses(watchYearId),
    enabled: Boolean(watchYearId),
  })

  // Reset class and section when year changes
  const handleYearChange = (e) => {
    setValue('academic_year', e.target.value)
    setValue('academic_class', '')
    setValue('section', '')
  }

  // Fetch Sections for selected class
  const { data: sections = [] } = useQuery({
    queryKey: ['sections', watchClassId],
    queryFn: () => academicsApi.getSections(watchClassId),
    enabled: Boolean(watchClassId),
  })

  // Reset section when class changes
  const handleClassChange = (e) => {
    setValue('academic_class', e.target.value)
    setValue('section', '')
  }

  // Search existing families for Option B
  const { data: matchedFamilies = [], isLoading: isSearchingFamilies } = useQuery({
    queryKey: ['search-families-admission', familySearchTerm],
    queryFn: () => guardiansApi.searchFamiliesForAdmission(familySearchTerm.trim()),
    enabled: familyWorkflow === 'EXISTING',
  })

  // Guardian Management Handlers for Option A
  const handleAddGuardian = () => {
    setGuardians((prev) => [
      ...prev,
      {
        full_name: '',
        mobile_number: '',
        email: '',
        occupation: '',
        address: '',
        relationship_type: prev.length === 1 ? 'MOTHER' : 'OTHER',
      },
    ])
  }

  const handleRemoveGuardian = (index) => {
    if (guardians.length <= 1) return
    setGuardians((prev) => prev.filter((_, idx) => idx !== index))
    if (primaryGuardianIndex === index) {
      setPrimaryGuardianIndex(0)
    } else if (primaryGuardianIndex > index) {
      setPrimaryGuardianIndex((prev) => prev - 1)
    }
  }

  const handleGuardianFieldChange = (index, field, value) => {
    setGuardians((prev) =>
      prev.map((g, idx) => (idx === index ? { ...g, [field]: value } : g))
    )
  }

  // Option B: Select Family Handler
  const handleSelectFamily = (fam) => {
    setSelectedFamily(fam)
    // Pre-select all guardians in family with default relationship types
    const initialMap = {}
    fam.guardians?.forEach((g) => {
      initialMap[g.id] = {
        selected: true,
        relationship_type: g.is_primary ? 'FATHER' : 'MOTHER',
      }
    })
    setSelectedGuardiansMap(initialMap)
  }

  const createStudentMutation = useMutation({
    mutationFn: (payload) => studentsApi.createStudent(payload),
    onSuccess: (data) => {
      setCreatedStudentData(data)
      setOnboardingModalOpen(true)
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp) {
        if (typeof resp === 'string') {
          setErrorMessage(resp)
        } else if (typeof resp === 'object') {
          const firstKey = Object.keys(resp)[0]
          const firstVal = resp[firstKey]
          const msg = Array.isArray(firstVal) ? firstVal[0] : String(firstVal)
          setErrorMessage(`${firstKey}: ${msg}`)
        }
      } else {
        setErrorMessage('Failed to register student. Please check all fields.')
      }
    },
  })

  const onSubmit = (data) => {
    setErrorMessage(null)

    // Construct and validate family_data
    let familyDataPayload = null

    if (familyWorkflow === 'NEW') {
      for (let i = 0; i < guardians.length; i++) {
        const g = guardians[i]
        if (!g.full_name.trim()) {
          setErrorMessage(`Guardian ${i + 1}: Full Name is required.`)
          return
        }
        if (!g.mobile_number.trim()) {
          setErrorMessage(`Guardian ${i + 1}: Mobile Number is required.`)
          return
        }
      }

      familyDataPayload = {
        workflow: 'NEW',
        family_label: familyLabel.trim(),
        primary_guardian_index: primaryGuardianIndex,
        guardians: guardians.map((g, idx) => ({
          full_name: g.full_name.trim(),
          mobile_number: g.mobile_number.trim(),
          email: g.email.trim(),
          occupation: g.occupation.trim(),
          address: g.address.trim(),
          relationship_type: g.relationship_type,
          is_primary: idx === primaryGuardianIndex,
        })),
      }
    } else {
      // Option B
      if (!selectedFamily) {
        setErrorMessage('Please select an existing family from the directory.')
        return
      }

      const selectedList = Object.entries(selectedGuardiansMap)
        .filter(([_, val]) => val.selected)
        .map(([guardianId, val]) => ({
          guardian_id: guardianId,
          relationship_type: val.relationship_type || 'OTHER',
        }))

      if (selectedList.length === 0) {
        setErrorMessage('Please link at least one guardian from the selected family to this student.')
        return
      }

      familyDataPayload = {
        workflow: 'EXISTING',
        family_id: selectedFamily.id,
        selected_guardians: selectedList,
      }
    }

    const payload = {
      first_name: data.first_name.trim(),
      middle_name: data.middle_name.trim(),
      last_name: data.last_name.trim(),
      date_of_birth: data.date_of_birth,
      gender: data.gender,
      blood_group: data.blood_group,
      email: data.email?.trim() || '',
      mobile_number: data.mobile_number?.trim() || '',
      address_line1: data.address_line1?.trim() || '',
      address_line2: data.address_line2?.trim() || '',
      city: data.city?.trim() || '',
      state: data.state?.trim() || '',
      postal_code: data.postal_code?.trim() || '',
      family_data: familyDataPayload,
    }

    if (data.include_enrolment) {
      payload.enrolment = {
        academic_year: data.academic_year,
        academic_class: data.academic_class,
        section: data.section,
      }
    }

    createStudentMutation.mutate(payload)
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2 text-sm text-muted-foreground mb-1">
            <Link to="/students" className="hover:text-primary transition">
              Students
            </Link>
            <span>/</span>
            <span className="font-semibold text-foreground">New Admission</span>
          </div>
          <h1 className="text-2xl font-bold text-foreground">Student Admission & Enrollment</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Register student identity, establish family & guardian relationships, and assign initial academic placement.
          </p>
        </div>
      </div>

      {errorMessage && (
        <Alert variant="danger" onClose={() => setErrorMessage(null)}>
          {errorMessage}
        </Alert>
      )}

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Section 1: Personal Demographics */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
          <div className="border-b border-border pb-3">
            <h2 className="text-base font-bold text-foreground">1. Student Identification & Demographics</h2>
            <p className="text-xs text-muted-foreground">Official student identity details and vital records.</p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="sm:col-span-1 p-3.5 bg-primary/10/50 rounded-xl border border-primary/30 flex flex-col justify-center">
              <span className="text-xs font-semibold text-primary uppercase tracking-wider">
                Admission Number
              </span>
              <span className="text-sm font-semibold text-foreground mt-0.5">
                Auto-Generated
              </span>
              <span className="text-xs text-primary/80 mt-0.5">
                Assigned sequentially upon save based on School Settings.
              </span>
            </div>

            <div className="sm:col-span-1">
              <Input
                label="Date of Birth *"
                type="date"
                error={errors.date_of_birth?.message}
                {...register('date_of_birth')}
              />
            </div>

            <div className="sm:col-span-1">
              <label className="block text-sm font-medium text-foreground mb-1">Gender *</label>
              <AppSelect
                className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-hidden focus:ring-2 focus:ring-ring"
                {...register('gender')}
              >
                <option value="NOT_SPECIFIED">Not Specified</option>
                <option value="MALE">Male</option>
                <option value="FEMALE">Female</option>
                <option value="OTHER">Other</option>
              </AppSelect>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Input
              label="First Name *"
              placeholder="e.g. Aarav"
              error={errors.first_name?.message}
              {...register('first_name')}
            />
            <Input
              label="Middle Name"
              placeholder="e.g. Kumar"
              error={errors.middle_name?.message}
              {...register('middle_name')}
            />
            <Input
              label="Last Name *"
              placeholder="e.g. Patel"
              error={errors.last_name?.message}
              {...register('last_name')}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Blood Group</label>
              <AppSelect
                className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-hidden focus:ring-2 focus:ring-ring"
                {...register('blood_group')}
              >
                <option value="UNKNOWN">Unknown / Not Tested</option>
                <option value="A+">A+</option>
                <option value="A-">A-</option>
                <option value="B+">B+</option>
                <option value="B-">B-</option>
                <option value="AB+">AB+</option>
                <option value="AB-">AB-</option>
                <option value="O+">O+</option>
                <option value="O-">O-</option>
              </AppSelect>
            </div>
            <Input
              label="Student Personal Email"
              type="email"
              placeholder="e.g. student@school.org"
              error={errors.email?.message}
              {...register('email')}
            />
            <Input
              label="Student Personal Mobile"
              placeholder="e.g. +91 9876543210"
              error={errors.mobile_number?.message}
              {...register('mobile_number')}
            />
          </div>
        </div>

        {/* Section 2: Residential Address */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-4">
          <div className="border-b border-border pb-3">
            <h2 className="text-base font-bold text-foreground">2. Residential Address</h2>
            <p className="text-xs text-muted-foreground">Permanent living location for transportation and communications.</p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Address Line 1"
              placeholder="House/flat number, building name, street"
              {...register('address_line1')}
            />
            <Input
              label="Address Line 2"
              placeholder="Apartment, locality, landmark"
              {...register('address_line2')}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Input label="City / Town" placeholder="e.g. Ahmedabad" {...register('city')} />
            <Input label="State" placeholder="e.g. Gujarat" {...register('state')} />
            <Input label="Postal Code" placeholder="e.g. 380015" {...register('postal_code')} />
          </div>
        </div>

        {/* Section 3: Family & Guardian Details (Core Requirement) */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-5">
          <div className="border-b border-border pb-3">
            <h2 className="text-base font-bold text-foreground">3. Family & Guardian Details</h2>
            <p className="text-xs text-muted-foreground">
              Establish family unit membership and student-specific guardian relationships.
            </p>

            {/* Workflow Mode Selector */}
            <div className="mt-4 flex flex-col sm:flex-row gap-3">
              <label
                className={`flex-1 flex items-start gap-3 p-3.5 rounded-xl border cursor-pointer transition ${
                  familyWorkflow === 'NEW'
                    ? 'border-primary bg-primary/10/30 ring-1 ring-ring'
                    : 'border-border hover:border-border'
                }`}
              >
                <input
                  type="radio"
                  name="family_workflow"
                  checked={familyWorkflow === 'NEW'}
                  onChange={() => setFamilyWorkflow('NEW')}
                  className="mt-0.5 text-primary focus:ring-ring"
                />
                <div>
                  <span className="font-bold text-sm text-foreground block">
                    Option A — Create a New Family
                  </span>
                  <span className="text-xs text-muted-foreground">
                    For new admissions with no siblings currently enrolled in the school.
                  </span>
                </div>
              </label>

              <label
                className={`flex-1 flex items-start gap-3 p-3.5 rounded-xl border cursor-pointer transition ${
                  familyWorkflow === 'EXISTING'
                    ? 'border-primary bg-primary/10/30 ring-1 ring-ring'
                    : 'border-border hover:border-border'
                }`}
              >
                <input
                  type="radio"
                  name="family_workflow"
                  checked={familyWorkflow === 'EXISTING'}
                  onChange={() => setFamilyWorkflow('EXISTING')}
                  className="mt-0.5 text-primary focus:ring-ring"
                />
                <div>
                  <span className="font-bold text-sm text-foreground block">
                    Option B — Select an Existing Family (Sibling Admission)
                  </span>
                  <span className="text-xs text-muted-foreground">
                    Reuse registered guardians for siblings without duplicating personal records.
                  </span>
                </div>
              </label>
            </div>
          </div>

          {/* Workflow A: Create New Family */}
          {familyWorkflow === 'NEW' && (
            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  Family Label / Household Name (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. Agrawal Household (admin note; search aid only)"
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
                  value={familyLabel}
                  onChange={(e) => setFamilyLabel(e.target.value)}
                />
                <p className="text-xs text-muted-foreground mt-1">
                  Note: The primary guardian's full name is always used as the official family display name.
                </p>
              </div>

              {/* Guardians List */}
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-foreground uppercase tracking-wider">
                    Guardians ({guardians.length})
                  </h3>
                  <button
                    type="button"
                    onClick={handleAddGuardian}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-primary/10 hover:bg-primary/15 text-primary font-semibold text-xs rounded-lg transition cursor-pointer"
                  >
                    + Add Another Guardian
                  </button>
                </div>

                {guardians.map((guardian, idx) => (
                  <div
                    key={idx}
                    className={`p-4 rounded-xl border transition ${
                      primaryGuardianIndex === idx
                        ? 'border-primary/30 bg-primary/10/20 ring-1 ring-indigo-200'
                        : 'border-border bg-muted/50'
                    }`}
                  >
                    <div className="flex items-center justify-between border-b border-border/60 pb-3 mb-3">
                      <div className="flex items-center gap-2.5">
                        <span className="text-xs font-bold px-2.5 py-1 rounded-md bg-muted text-foreground">
                          Guardian {idx + 1}
                        </span>

                        <label className="flex items-center gap-1.5 cursor-pointer text-xs font-semibold text-foreground">
                          <input
                            type="radio"
                            name="primary_guardian_selector"
                            checked={primaryGuardianIndex === idx}
                            onChange={() => setPrimaryGuardianIndex(idx)}
                            className="text-primary focus:ring-ring"
                          />
                          <span>Primary Guardian for Family</span>
                        </label>
                      </div>

                      {guardians.length > 1 && (
                        <button
                          type="button"
                          onClick={() => handleRemoveGuardian(idx)}
                          className="text-xs text-rose-600 hover:text-rose-800 font-semibold cursor-pointer"
                        >
                          Remove
                        </button>
                      )}
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <Input
                        label="Full Name *"
                        placeholder="e.g. Ramesh Kumar Agrawal"
                        value={guardian.full_name}
                        onChange={(e) => handleGuardianFieldChange(idx, 'full_name', e.target.value)}
                        required
                      />

                      <Input
                        label="Mobile Number *"
                        placeholder="e.g. +91 9876543210"
                        value={guardian.mobile_number}
                        onChange={(e) => handleGuardianFieldChange(idx, 'mobile_number', e.target.value)}
                        required
                      />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-3">
                      <Input
                        label="Email Address"
                        type="email"
                        placeholder="e.g. ramesh@example.com"
                        value={guardian.email}
                        onChange={(e) => handleGuardianFieldChange(idx, 'email', e.target.value)}
                      />

                      <Input
                        label="Occupation"
                        placeholder="e.g. Structural Engineer"
                        value={guardian.occupation}
                        onChange={(e) => handleGuardianFieldChange(idx, 'occupation', e.target.value)}
                      />

                      <div>
                        <label className="block text-sm font-medium text-foreground mb-1">
                          Relationship to this Child *
                        </label>
                        <AppSelect
                          className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-hidden focus:ring-2 focus:ring-ring"
                          value={guardian.relationship_type}
                          onChange={(e) => handleGuardianFieldChange(idx, 'relationship_type', e.target.value)}
                        >
                          <option value="FATHER">Father</option>
                          <option value="MOTHER">Mother</option>
                          <option value="STEP_FATHER">Step-father</option>
                          <option value="STEP_MOTHER">Step-mother</option>
                          <option value="LEGAL_GUARDIAN">Legal Guardian</option>
                          <option value="GRANDFATHER">Grandfather</option>
                          <option value="GRANDMOTHER">Grandmother</option>
                          <option value="OTHER">Other Relative</option>
                        </AppSelect>
                      </div>
                    </div>

                    <div className="mt-3">
                      <label className="block text-xs font-medium text-muted-foreground mb-1">
                        Residential Address (Optional)
                      </label>
                      <input
                        type="text"
                        placeholder="Guardian address if different from student"
                        className="w-full px-3 py-1.5 border border-border rounded-lg text-xs focus:outline-hidden focus:ring-2 focus:ring-ring bg-background"
                        value={guardian.address}
                        onChange={(e) => handleGuardianFieldChange(idx, 'address', e.target.value)}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Workflow B: Select Existing Family (Sibling) */}
          {familyWorkflow === 'EXISTING' && (
            <div className="space-y-5">
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  Search Registered Families
                </label>
                <input
                  type="text"
                  placeholder="Search by Primary Guardian name, any guardian name, mobile number, or family label..."
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm focus:outline-hidden focus:ring-2 focus:ring-ring"
                  value={familySearchTerm}
                  onChange={(e) => setFamilySearchTerm(e.target.value)}
                />
              </div>

              {/* Matched Families List */}
              {isSearchingFamilies ? (
                <div className="p-4 text-xs text-muted-foreground text-center">Searching registered families...</div>
              ) : matchedFamilies.length === 0 ? (
                <div className="p-4 bg-muted/50 border border-dashed border-border rounded-xl text-center text-xs text-muted-foreground">
                  No matching families found. Try searching by phone number or primary guardian name.
                </div>
              ) : (
                <div className="space-y-2.5 max-h-60 overflow-y-auto pr-1">
                  {matchedFamilies.map((fam) => (
                    <div
                      key={fam.id}
                      onClick={() => handleSelectFamily(fam)}
                      className={`p-3.5 rounded-xl border cursor-pointer transition flex flex-col sm:flex-row sm:items-center justify-between gap-2 ${
                        selectedFamily?.id === fam.id
                          ? 'border-primary bg-primary/10/40 ring-1 ring-ring'
                          : 'border-border hover:border-border bg-background'
                      }`}
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-sm text-foreground">
                            {fam.primary_guardian_name}
                          </span>
                          {fam.family_label && (
                            <span className="text-xs text-muted-foreground font-medium">
                              ({fam.family_label})
                            </span>
                          )}
                        </div>
                        <div className="text-xs text-muted-foreground mt-0.5">
                          {fam.other_guardian_names?.length > 0 && (
                            <span>Other guardians: {fam.other_guardian_names.join(', ')} • </span>
                          )}
                          <span>{fam.children_count} {fam.children_count === 1 ? 'child' : 'children'} enrolled</span>
                        </div>
                      </div>

                      <button
                        type="button"
                        className={`text-xs px-3 py-1.5 rounded-lg font-semibold transition ${
                          selectedFamily?.id === fam.id
                            ? 'bg-primary text-white'
                            : 'bg-muted text-foreground hover:bg-muted'
                        }`}
                      >
                        {selectedFamily?.id === fam.id ? 'Selected' : 'Select Family'}
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {/* Selected Family Guardians Configuration */}
              {selectedFamily && (
                <div className="p-4 bg-primary/10/40 border border-primary/30 rounded-xl space-y-4">
                  <div className="flex items-center justify-between border-b border-primary/30 pb-2">
                    <div>
                      <h4 className="font-bold text-sm text-primary">
                        Selected Family: {selectedFamily.primary_guardian_name}
                      </h4>
                      <p className="text-xs text-primary">
                        Choose which existing guardians apply to this student and specify relationship types.
                      </p>
                    </div>
                  </div>

                  <div className="space-y-3">
                    {selectedFamily.guardians?.map((g) => {
                      const state = selectedGuardiansMap[g.id] || { selected: false, relationship_type: 'OTHER' }
                      return (
                        <div
                          key={g.id}
                          className="p-3 bg-background border border-border rounded-lg flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-sm"
                        >
                          <div className="flex items-center gap-3">
                            <input
                              type="checkbox"
                              id={`g_select_${g.id}`}
                              checked={state.selected}
                              onChange={(e) =>
                                setSelectedGuardiansMap((prev) => ({
                                  ...prev,
                                  [g.id]: { ...state, selected: e.target.checked },
                                }))
                              }
                              className="h-4 w-4 rounded border-border text-primary focus:ring-ring cursor-pointer"
                            />
                            <div>
                              <div className="flex items-center gap-2">
                                <label htmlFor={`g_select_${g.id}`} className="font-bold text-foreground cursor-pointer">
                                  {g.full_name}
                                </label>
                                {g.is_primary && (
                                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">
                                    Primary Guardian
                                  </span>
                                )}
                              </div>
                              <span className="text-xs text-muted-foreground">Phone: {g.mobile_number}</span>
                            </div>
                          </div>

                          {state.selected && (
                            <div className="flex items-center gap-2">
                              <span className="text-xs font-medium text-muted-foreground">Relationship:</span>
                              <AppSelect
                                className="px-2.5 py-1 text-xs rounded-lg border border-border bg-background focus:outline-hidden focus:ring-2 focus:ring-ring"
                                value={state.relationship_type}
                                onChange={(e) =>
                                  setSelectedGuardiansMap((prev) => ({
                                    ...prev,
                                    [g.id]: { ...state, relationship_type: e.target.value },
                                  }))
                                }
                              >
                                <option value="FATHER">Father</option>
                                <option value="MOTHER">Mother</option>
                                <option value="STEP_FATHER">Step-father</option>
                                <option value="STEP_MOTHER">Step-mother</option>
                                <option value="LEGAL_GUARDIAN">Legal Guardian</option>
                                <option value="GRANDFATHER">Grandfather</option>
                                <option value="GRANDMOTHER">Grandmother</option>
                                <option value="OTHER">Other Relative</option>
                              </AppSelect>
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Section 4: Initial Academic Enrolment */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-5">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <div>
              <h2 className="text-base font-bold text-foreground">4. Initial Academic Year Enrolment</h2>
              <p className="text-xs text-muted-foreground">
                Directly place student into an academic class and section cohort upon registration.
              </p>
            </div>
            <div className="flex items-center space-x-2">
              <input
                type="checkbox"
                id="include_enrolment"
                className="h-4 w-4 rounded border-border text-primary focus:ring-ring"
                {...register('include_enrolment')}
              />
              <label htmlFor="include_enrolment" className="text-sm font-semibold text-foreground cursor-pointer">
                Enroll Now
              </label>
            </div>
          </div>

          {watchIncludeEnrolment && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
              {/* Year Select */}
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  Academic Year *
                </label>
                <AppSelect
                  className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-hidden focus:ring-2 focus:ring-ring"
                  value={watchYearId}
                  onChange={handleYearChange}
                >
                  <option value="">-- Choose Academic Year --</option>
                  {years.map((y) => (
                    <option key={y.id} value={y.id}>
                      {y.name} {y.is_active ? '(Active)' : ''}
                    </option>
                  ))}
                </AppSelect>
                {errors.academic_year && (
                  <p className="mt-1 text-xs text-destructive">{errors.academic_year.message}</p>
                )}
              </div>

              {/* Class Select */}
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  Class Grade Offering *
                </label>
                <AppSelect
                  disabled={!watchYearId || academicClasses.length === 0}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-hidden focus:ring-2 focus:ring-ring disabled:opacity-50"
                  value={watchClassId}
                  onChange={handleClassChange}
                >
                  <option value="">-- Choose Class Offering --</option>
                  {academicClasses.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.class_grade_name}
                    </option>
                  ))}
                </AppSelect>
                {errors.academic_class && (
                  <p className="mt-1 text-xs text-destructive">{errors.academic_class.message}</p>
                )}
              </div>

              {/* Section Select */}
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  Section Cohort *
                </label>
                <AppSelect
                  disabled={!watchClassId || sections.length === 0}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-hidden focus:ring-2 focus:ring-ring disabled:opacity-50"
                  {...register('section')}
                >
                  <option value="">-- Choose Section Cohort --</option>
                  {sections.map((s) => (
                    <option key={s.id} value={s.id}>
                      Section {s.name}
                    </option>
                  ))}
                </AppSelect>
                {errors.section && (
                  <p className="mt-1 text-xs text-destructive">{errors.section.message}</p>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Submission Bar */}
        <div className="flex items-center justify-end space-x-4 pt-4 border-t border-border">
          <Link
            to="/students"
            className="px-5 py-2.5 text-sm font-medium text-muted-foreground hover:text-foreground bg-background border border-border hover:bg-muted/50 rounded-xl transition"
          >
            Cancel
          </Link>
          <Button
            type="submit"
            variant="primary"
            disabled={isSubmitting || createStudentMutation.isPending}
            className="py-2.5 px-6"
          >
            {createStudentMutation.isPending ? 'Registering Admission...' : 'Admit Student'}
          </Button>
        </div>
      </form>

      {/* Auto-generated Student + Guardian Onboarding Links Modal */}
      {createdStudentData && (
        <StudentOnboardingLinksModal
          isOpen={onboardingModalOpen}
          onClose={() => {
            setOnboardingModalOpen(false)
            navigate(`/students/${createdStudentData.id}`, {
              state: { message: `Student '${createdStudentData.full_name}' successfully registered!` },
            })
          }}
          studentData={createdStudentData}
        />
      )}
    </div>
  )
}

export default StudentCreatePage
