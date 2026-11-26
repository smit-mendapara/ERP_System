import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import staffApi from '../api/staffApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'
import StaffInvitationModal from '../components/StaffInvitationModal'

import AppSelect from '@/components/ui/AppSelect'
export default function StaffCreatePage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [errorMessage, setErrorMessage] = useState('')
  const [createdStaffData, setCreatedStaffData] = useState(null)
  const [invitationModalOpen, setInvitationModalOpen] = useState(false)

  // Form State
  const [form, setForm] = useState({
    full_name: '',
    category: '',
    department: '',
    designation: '',
    gender: 'NOT_SPECIFIED',
    date_of_birth: '',
    joining_date: new Date().toISOString().split('T')[0],
    employment_type: 'PERMANENT',
    employment_status: 'ACTIVE',
    qualification: '',
    experience: '',
    mobile_number: '',
    email: '',
    address: '',
    emergency_contact_name: '',
    emergency_contact_number: '',
  })
  const [photoFile, setPhotoFile] = useState(null)
  const [photoPreview, setPhotoPreview] = useState(null)

  // Metadata queries
  const { data: categories = [] } = useQuery({
    queryKey: ['staff-categories'],
    queryFn: () => staffApi.getCategories({ is_active: 'true' }),
  })

  const { data: departments = [] } = useQuery({
    queryKey: ['staff-departments'],
    queryFn: () => staffApi.getDepartments({ is_active: 'true' }),
  })

  const { data: designations = [] } = useQuery({
    queryKey: ['staff-designations', form.department],
    queryFn: () => staffApi.getDesignations({ department: form.department || undefined, is_active: 'true' }),
  })

  const handlePhotoChange = (e) => {
    const file = e.target.files[0]
    if (file) {
      if (file.size > 2 * 1024 * 1024) {
        setErrorMessage('Profile photo must be smaller than 2MB.')
        return
      }
      setPhotoFile(file)
      setPhotoPreview(URL.createObjectURL(file))
    }
  }

  const createMutation = useMutation({
    mutationFn: (formData) => staffApi.createStaffMember(formData),
    onSuccess: (data) => {
      queryClient.invalidateQueries(['library-librarians'])
      setCreatedStaffData(data)
      setInvitationModalOpen(true)
    },
    onError: (err) => {
      const detail = err.response?.data
      if (detail && typeof detail === 'object') {
        const errors = Object.entries(detail)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`)
          .join(' | ')
        setErrorMessage(errors)
      } else {
        setErrorMessage(err.message || 'Failed to create staff member.')
      }
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setErrorMessage('')

    const formData = new FormData()
    Object.entries(form).forEach(([k, v]) => {
      if (v !== '' && v !== null && v !== undefined) {
        formData.append(k, v)
      }
    })
    if (photoFile) {
      formData.append('photo', photoFile)
    }

    createMutation.mutate(formData)
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Breadcrumb Header */}
      <div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
          <Link to="/" className="hover:text-foreground">Overview</Link>
          <span>/</span>
          <Link to="/staff" className="hover:text-foreground">Staff Management</Link>
          <span>/</span>
          <span className="text-foreground font-semibold">Onboard Staff</span>
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Onboard New Staff Member</h1>
        <p className="text-sm text-muted-foreground mt-0.5">
          Register employee details. An official Employee ID and a single-use login invitation token will be generated automatically.
        </p>
      </div>

      {errorMessage && <Alert variant="danger">{errorMessage}</Alert>}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Section 1: Institutional & Employment Details */}
        <div className="bg-background p-6 rounded-xl border border-border shadow-xs space-y-4">
          <h2 className="text-base font-bold text-foreground border-b border-border pb-2 flex items-center gap-2">
            <span className="w-6 h-6 rounded-full bg-primary/15 text-primary flex items-center justify-center text-xs font-bold">1</span>
            Institutional Employment Details
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">
                Staff Category <span className="text-destructive">*</span>
              </label>
              <AppSelect
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
                required
              >
                <option value="">— Select Category —</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} {c.is_teaching ? '(Teaching)' : '(Non-Teaching)'}
                  </option>
                ))}
              </AppSelect>
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Department</label>
              <AppSelect
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value, designation: '' })}
                className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              >
                <option value="">— Select Department —</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>{d.name} ({d.code})</option>
                ))}
              </AppSelect>
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Designation / Title</label>
              <AppSelect
                value={form.designation}
                onChange={(e) => setForm({ ...form, designation: e.target.value })}
                className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              >
                <option value="">— Select Designation —</option>
                {designations.map((d) => (
                  <option key={d.id} value={d.id}>{d.name}</option>
                ))}
              </AppSelect>
            </div>

            <div>
              <Input
                label="Joining Date"
                type="date"
                value={form.joining_date}
                onChange={(e) => setForm({ ...form, joining_date: e.target.value })}
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Employment Type</label>
              <AppSelect
                value={form.employment_type}
                onChange={(e) => setForm({ ...form, employment_type: e.target.value })}
                className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              >
                <option value="PERMANENT">Permanent</option>
                <option value="CONTRACT">Contract</option>
                <option value="PART_TIME">Part-Time</option>
                <option value="TEMPORARY">Temporary</option>
              </AppSelect>
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Employment Status</label>
              <AppSelect
                value={form.employment_status}
                onChange={(e) => setForm({ ...form, employment_status: e.target.value })}
                className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              >
                <option value="ACTIVE">Active</option>
                <option value="ON_LEAVE">On Leave</option>
                <option value="RESIGNED">Resigned</option>
                <option value="TERMINATED">Terminated</option>
              </AppSelect>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            <Input
              label="Qualification / Degrees"
              placeholder="e.g. M.Sc. Mathematics, B.Ed."
              value={form.qualification}
              onChange={(e) => setForm({ ...form, qualification: e.target.value })}
            />
            <Input
              label="Prior Experience"
              placeholder="e.g. 5 years teaching in CBSE schools"
              value={form.experience}
              onChange={(e) => setForm({ ...form, experience: e.target.value })}
            />
          </div>
        </div>

        {/* Section 2: Personal & Contact Information */}
        <div className="bg-background p-6 rounded-xl border border-border shadow-xs space-y-4">
          <h2 className="text-base font-bold text-foreground border-b border-border pb-2 flex items-center gap-2">
            <span className="w-6 h-6 rounded-full bg-primary/15 text-primary flex items-center justify-center text-xs font-bold">2</span>
            Personal & Contact Information
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="md:col-span-2">
              <Input
                label="Full Legal Name"
                placeholder="e.g. Dr. Jane Smith"
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Gender</label>
              <AppSelect
                value={form.gender}
                onChange={(e) => setForm({ ...form, gender: e.target.value })}
                className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
              >
                <option value="NOT_SPECIFIED">Not Specified</option>
                <option value="MALE">Male</option>
                <option value="FEMALE">Female</option>
                <option value="OTHER">Other</option>
              </AppSelect>
            </div>

            <div>
              <Input
                label="Date of Birth"
                type="date"
                value={form.date_of_birth}
                onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
              />
            </div>

            <div>
              <Input
                label="Primary Mobile Number"
                type="tel"
                placeholder="+91 9876543210"
                value={form.mobile_number}
                onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
                required
              />
            </div>

            <div>
              <Input
                label="Email Address"
                type="email"
                placeholder="staff@school.edu"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Residential Address</label>
            <textarea
              rows={2}
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5"
              placeholder="Current residential or mailing address..."
            />
          </div>

          {/* Photo & Emergency Contact */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Profile Photo (Max 2MB)</label>
              <div className="flex items-center gap-4">
                {photoPreview ? (
                  <img src={photoPreview} alt="Preview" className="w-14 h-14 rounded-full object-cover border" />
                ) : (
                  <div className="w-14 h-14 rounded-full bg-muted border border-border flex items-center justify-center text-muted-foreground text-xs">
                    No photo
                  </div>
                )}
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={handlePhotoChange}
                  className="text-xs text-muted-foreground file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-primary/10 file:text-primary hover:file:bg-primary/15 cursor-pointer"
                />
              </div>
            </div>

            <div className="space-y-3">
              <Input
                label="Emergency Contact Name"
                placeholder="e.g. Spouse / Relative Name"
                value={form.emergency_contact_name}
                onChange={(e) => setForm({ ...form, emergency_contact_name: e.target.value })}
              />
              <Input
                label="Emergency Contact Number"
                placeholder="+91 9876543219"
                value={form.emergency_contact_number}
                onChange={(e) => setForm({ ...form, emergency_contact_number: e.target.value })}
              />
            </div>
          </div>
        </div>

        {/* Notice Card */}
        <div className="bg-primary/10 border border-primary/30 rounded-xl p-4 flex items-start gap-3 text-xs text-primary">
          <svg className="w-5 h-5 text-primary shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <div className="space-y-1">
            <p className="font-semibold text-indigo-950">Automated Employee ID & Single-Use Onboarding Link</p>
            <p>
              Submitting this registration automatically calculates the next unique Employee ID using the institution's configured prefix and sequence. A single-use 24-hour invitation link will be produced immediately.
            </p>
          </div>
        </div>

        {/* Buttons */}
        <div className="flex items-center justify-end gap-3">
          <Button type="button" variant="secondary" onClick={() => navigate('/staff')}>
            Cancel
          </Button>
          <Button type="submit" disabled={createMutation.isPending}>
            {createMutation.isPending ? 'Generating Records...' : 'Complete Onboarding & Generate Link'}
          </Button>
        </div>
      </form>

      {/* Staff Invitation Modal shown right after successful onboarding */}
      {createdStaffData && (
        <StaffInvitationModal
          isOpen={invitationModalOpen}
          onClose={() => {
            setInvitationModalOpen(false)
            navigate(`/staff/${createdStaffData.id}`)
          }}
          invitation={createdStaffData.invitation}
          staffName={createdStaffData.full_name}
          employeeId={createdStaffData.employee_id}
        />
      )}
    </div>
  )
}

