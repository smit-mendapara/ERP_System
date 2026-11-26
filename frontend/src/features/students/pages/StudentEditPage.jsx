import { useEffect, useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import studentsApi from '../api/studentsApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'

import AppSelect from '@/components/ui/AppSelect'
const studentEditSchema = z.object({
  first_name: z.string().min(1, 'First name is required'),
  middle_name: z.string().optional(),
  last_name: z.string().min(1, 'Last name is required'),
  date_of_birth: z.string().min(1, 'Date of birth is required'),
  gender: z.enum(['MALE', 'FEMALE', 'OTHER', 'NOT_SPECIFIED']),
  blood_group: z.enum(['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'UNKNOWN']).default('UNKNOWN'),
  email: z.string().email('Invalid email address').optional().or(z.literal('')),
  mobile_number: z.string().optional(),
  address_line1: z.string().optional(),
  address_line2: z.string().optional(),
  city: z.string().optional(),
  state: z.string().optional(),
  postal_code: z.string().optional(),
  emergency_contact_name: z.string().optional(),
  emergency_contact_number: z.string().optional(),
  status: z.enum(['ACTIVE', 'INACTIVE', 'GRADUATED']),
})

export function StudentEditPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [errorMessage, setErrorMessage] = useState(null)

  const { data: student, isLoading } = useQuery({
    queryKey: ['student', id],
    queryFn: () => studentsApi.getStudent(id),
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(studentEditSchema),
  })

  useEffect(() => {
    if (student) {
      reset({
        first_name: student.first_name || '',
        middle_name: student.middle_name || '',
        last_name: student.last_name || '',
        date_of_birth: student.date_of_birth || '',
        gender: student.gender || 'NOT_SPECIFIED',
        blood_group: student.blood_group || 'UNKNOWN',
        email: student.email || '',
        mobile_number: student.mobile_number || '',
        address_line1: student.address_line1 || '',
        address_line2: student.address_line2 || '',
        city: student.city || '',
        state: student.state || '',
        postal_code: student.postal_code || '',
        emergency_contact_name: student.emergency_contact_name || '',
        emergency_contact_number: student.emergency_contact_number || '',
        status: student.status || 'ACTIVE',
      })
    }
  }, [student, reset])

  const updateMutation = useMutation({
    mutationFn: (data) => studentsApi.updateStudent(id, data),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ['student', id] })
      queryClient.invalidateQueries({ queryKey: ['students'] })
      navigate(`/students/${id}`, {
        state: { message: `Student profile for '${updated.full_name}' successfully updated.` },
      })
    },
    onError: (err) => {
      const detail =
        err.response?.data?.detail ||
        err.response?.data?.first_name?.[0] ||
        err.response?.data?.date_of_birth?.[0] ||
        'Failed to update profile.'
      setErrorMessage(detail)
    },
  })

  const onSubmit = (formData) => {
    setErrorMessage(null)
    updateMutation.mutate(formData)
  }

  if (isLoading) {
    return (
      <div className="py-20 text-center text-sm text-muted-foreground">
        <div className="h-8 w-8 border-3 border-primary/30 border-t-indigo-600 rounded-full animate-spin mx-auto mb-3"></div>
        Loading profile editor...
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center space-x-2 text-sm text-muted-foreground">
        <Link to="/students" className="hover:text-primary transition">
          Students
        </Link>
        <span>/</span>
        <Link to={`/students/${id}`} className="hover:text-primary transition">
          {student?.full_name}
        </Link>
        <span>/</span>
        <span className="font-semibold text-foreground">Edit Profile</span>
      </div>

      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Edit Student Profile</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Update personal attributes, address records, and contact details. Historical enrolments are preserved.
        </p>
      </div>

      {errorMessage && (
        <Alert variant="danger" onClose={() => setErrorMessage(null)}>
          {errorMessage}
        </Alert>
      )}

      {/* Admission Number Immutability Callout */}
      <div className="p-4 bg-muted/50 border border-border rounded-2xl flex items-center justify-between text-xs">
        <div className="flex items-center space-x-2">
          <span className="font-semibold text-muted-foreground">Admission Number:</span>
          <span className="font-mono font-bold text-foreground bg-background px-2.5 py-1 rounded border border-border">
            {student?.admission_number}
          </span>
        </div>
        <span className="text-muted-foreground italic">
          Permanent institutional admission identifier cannot be altered via profile edits.
        </span>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Personal Details */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-5">
          <h2 className="text-base font-bold text-foreground border-b border-border pb-3">
            Personal Information
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Input
              label="First Name *"
              error={errors.first_name?.message}
              {...register('first_name')}
            />
            <Input
              label="Middle Name"
              error={errors.middle_name?.message}
              {...register('middle_name')}
            />
            <Input
              label="Last Name *"
              error={errors.last_name?.message}
              {...register('last_name')}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Input
              label="Date of Birth *"
              type="date"
              error={errors.date_of_birth?.message}
              {...register('date_of_birth')}
            />
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Gender *</label>
              <AppSelect
                className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                {...register('gender')}
              >
                <option value="NOT_SPECIFIED">Not Specified</option>
                <option value="MALE">Male</option>
                <option value="FEMALE">Female</option>
                <option value="OTHER">Other</option>
              </AppSelect>
            </div>
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Blood Group</label>
              <AppSelect
                className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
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
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Student Email"
              type="email"
              error={errors.email?.message}
              {...register('email')}
            />
            <Input
              label="Mobile Number"
              error={errors.mobile_number?.message}
              {...register('mobile_number')}
            />
          </div>

          <div className="pt-2">
            <label className="block text-sm font-medium text-foreground mb-1">Account Lifecycle Status</label>
            <AppSelect
              className="w-full sm:w-60 px-3 py-2 text-sm rounded-lg border border-border bg-background focus:outline-none focus:ring-2 focus:ring-ring"
              {...register('status')}
            >
              <option value="ACTIVE">Active</option>
              <option value="INACTIVE">Inactive (Deactivated)</option>
              <option value="GRADUATED">Graduated</option>
            </AppSelect>
          </div>
        </div>

        {/* Address and Emergency Contact */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs space-y-5">
          <h2 className="text-base font-bold text-foreground border-b border-border pb-3">
            Address & Emergency Contact
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input label="Address Line 1" {...register('address_line1')} />
            <Input label="Address Line 2" {...register('address_line2')} />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Input label="City" {...register('city')} />
            <Input label="State" {...register('state')} />
            <Input label="Postal Code" {...register('postal_code')} />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-border">
            <Input label="Emergency Contact Name" {...register('emergency_contact_name')} />
            <Input label="Emergency Contact Phone" {...register('emergency_contact_number')} />
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-end space-x-3 pt-4">
          <Link
            to={`/students/${id}`}
            className="px-5 py-2.5 rounded-xl border border-border text-sm font-semibold text-foreground hover:bg-muted/50 transition"
          >
            Cancel
          </Link>
          <Button
            type="submit"
            variant="primary"
            className="px-6 py-2.5 text-sm font-semibold shadow-xs"
            disabled={isSubmitting}
          >
            {isSubmitting ? 'Saving Changes...' : 'Save Profile Changes'}
          </Button>
        </div>
      </form>
    </div>
  )
}

export default StudentEditPage
