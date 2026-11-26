import React, { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import schoolSettingsApi from '../api/schoolSettingsApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'

const profileSchema = z.object({
  name: z.string().min(2, 'School name must be at least 2 characters'),
  address: z.string().min(5, 'Address must be at least 5 characters'),
  contact_number: z.string().min(5, 'Contact number is required'),
  email: z.string().email('Please enter a valid official email address'),
  website: z.string().url('Please enter a valid URL (e.g. https://school.edu)').or(z.literal('')),
  description: z.string().optional(),
})

export function SchoolProfileForm() {
  const queryClient = useQueryClient()
  const [logoFile, setLogoFile] = useState(null)
  const [logoPreview, setLogoPreview] = useState(null)
  const [feedback, setFeedback] = useState(null)

  const { data: profile, isLoading, isError, error } = useQuery({
    queryKey: ['schoolProfile'],
    queryFn: schoolSettingsApi.getProfile,
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      name: '',
      address: '',
      contact_number: '',
      email: '',
      website: '',
      description: '',
    },
  })

  useEffect(() => {
    if (profile) {
      reset({
        name: profile.name || '',
        address: profile.address || '',
        contact_number: profile.contact_number || '',
        email: profile.email || '',
        website: profile.website || '',
        description: profile.description || '',
      })
      if (profile.logo_url) {
        setLogoPreview(profile.logo_url)
      }
    }
  }, [profile, reset])

  const mutation = useMutation({
    mutationFn: schoolSettingsApi.updateProfile,
    onSuccess: (updatedData) => {
      queryClient.setQueryData(['schoolProfile'], updatedData)
      setFeedback({ type: 'success', message: 'School profile updated successfully.' })
    },
    onError: (err) => {
      const msg = err.response?.data?.detail || err.response?.data?.name?.[0] || 'Failed to update school profile.'
      setFeedback({ type: 'error', message: msg })
    },
  })

  const handleLogoChange = (e) => {
    const file = e.target.files?.[0]
    if (file) {
      if (file.size > 2 * 1024 * 1024) {
        setFeedback({ type: 'error', message: 'Logo file size exceeds 2 MB limit.' })
        return
      }
      setLogoFile(file)
      setLogoPreview(URL.createObjectURL(file))
    }
  }

  const onSubmit = (values) => {
    setFeedback(null)
    const formData = new FormData()
    formData.append('name', values.name)
    formData.append('address', values.address)
    formData.append('contact_number', values.contact_number)
    formData.append('email', values.email)
    formData.append('website', values.website || '')
    formData.append('description', values.description || '')

    if (logoFile) {
      formData.append('logo', logoFile)
    }

    mutation.mutate(formData)
  }

  if (isLoading) {
    return <div className="p-8 text-center text-sm text-muted-foreground">Loading school profile...</div>
  }

  if (isError) {
    return (
      <Alert type="error" title="Failed to Load Profile">
        {error?.response?.data?.detail || 'Unable to connect to the backend settings service.'}
      </Alert>
    )
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      {feedback && (
        <Alert type={feedback.type}>
          {feedback.message}
        </Alert>
      )}

      {/* Logo Section */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center gap-6 p-4 rounded-xl bg-muted/50 border border-border">
        <div className="h-20 w-20 rounded-xl bg-background border border-border flex items-center justify-center overflow-hidden shrink-0 shadow-xs">
          {logoPreview ? (
            <img src={logoPreview} alt="School Logo" className="h-full w-full object-contain p-1" />
          ) : (
            <span className="text-xs font-semibold text-muted-foreground">No Logo</span>
          )}
        </div>
        <div>
          <label className="block text-sm font-medium text-foreground">Official School Logo</label>
          <p className="text-xs text-muted-foreground mt-0.5">Upload a PNG, JPG, or WebP image up to 2 MB.</p>
          <input
            type="file"
            accept=".png,.jpg,.jpeg,.webp"
            onChange={handleLogoChange}
            className="mt-2 block w-full text-xs text-muted-foreground file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-primary/10 file:text-primary hover:file:bg-primary/15 transition cursor-pointer"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Input
          label="School Legal Name"
          required
          {...register('name')}
          error={errors.name?.message}
          placeholder="e.g. St. Xavier International Academy"
        />

        <Input
          label="Official Email Address"
          type="email"
          required
          {...register('email')}
          error={errors.email?.message}
          placeholder="admin@school.edu"
        />

        <Input
          label="Primary Contact Number"
          required
          {...register('contact_number')}
          error={errors.contact_number?.message}
          placeholder="+1 555-0123"
        />

        <Input
          label="Website URL"
          type="url"
          {...register('website')}
          error={errors.website?.message}
          placeholder="https://myschool.edu"
          helperText="Optional official web address"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-foreground mb-1">
          Campus Address <span className="text-rose-500">*</span>
        </label>
        <textarea
          rows={3}
          {...register('address')}
          className="w-full rounded-lg border border-border px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:border-primary focus:outline-hidden focus:ring-2 focus:ring-indigo-200 transition shadow-xs"
          placeholder="Street, City, Postal Code"
        />
        {errors.address && <p className="mt-1 text-xs text-rose-600">{errors.address.message}</p>}
      </div>

      <div>
        <label className="block text-sm font-medium text-foreground mb-1">
          Description / Mission Statement
        </label>
        <textarea
          rows={2}
          {...register('description')}
          className="w-full rounded-lg border border-border px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:border-primary focus:outline-hidden focus:ring-2 focus:ring-indigo-200 transition shadow-xs"
          placeholder="Brief institutional overview or motto..."
        />
      </div>

      <div className="flex justify-end pt-2">
        <Button type="submit" loading={mutation.isPending}>
          Save School Profile
        </Button>
      </div>
    </form>
  )
}

export default SchoolProfileForm

