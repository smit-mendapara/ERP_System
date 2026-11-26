import { useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import staffApi from '../api/staffApi'
import Button from '@/components/ui/AppButton'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'

import AppSelect from '@/components/ui/AppSelect'
function StaffEditForm({ staff, id }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [errorMessage, setErrorMessage] = useState('')

  const [form, setForm] = useState({
    full_name: staff.full_name || '',
    category: staff.category || '',
    department: staff.department || '',
    designation: staff.designation || '',
    gender: staff.gender || 'NOT_SPECIFIED',
    date_of_birth: staff.date_of_birth || '',
    joining_date: staff.joining_date || '',
    employment_type: staff.employment_type || 'PERMANENT',
    employment_status: staff.employment_status || 'ACTIVE',
    qualification: staff.qualification || '',
    experience: staff.experience || '',
    mobile_number: staff.mobile_number || '',
    email: staff.email || '',
    address: staff.address || '',
    emergency_contact_name: staff.emergency_contact_name || '',
    emergency_contact_number: staff.emergency_contact_number || '',
  })
  const [photoFile, setPhotoFile] = useState(null)
  const [photoPreview, setPhotoPreview] = useState(staff.photo_url || null)

  const { data: categories = [] } = useQuery({
    queryKey: ['staff-categories'],
    queryFn: () => staffApi.getCategories(),
  })

  const { data: departments = [] } = useQuery({
    queryKey: ['staff-departments'],
    queryFn: () => staffApi.getDepartments(),
  })

  const { data: designations = [] } = useQuery({
    queryKey: ['staff-designations', form.department],
    queryFn: () => staffApi.getDesignations({ department: form.department || undefined }),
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

  const updateMutation = useMutation({
    mutationFn: (formData) => staffApi.updateStaffMember(id, formData),
    onSuccess: () => {
      queryClient.invalidateQueries(['staff-detail', id])
      queryClient.invalidateQueries(['staff-list'])
      queryClient.invalidateQueries(['library-librarians'])
      navigate(`/staff/${id}`)
    },
    onError: (err) => {
      const detail = err.response?.data
      if (detail && typeof detail === 'object') {
        const errors = Object.entries(detail)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`)
          .join(' | ')
        setErrorMessage(errors)
      } else {
        setErrorMessage(err.message || 'Failed to update staff member.')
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

    updateMutation.mutate(formData)
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
          <Link to="/" className="hover:text-foreground">Overview</Link>
          <span>/</span>
          <Link to="/staff" className="hover:text-foreground">Staff Management</Link>
          <span>/</span>
          <Link to={`/staff/${id}`} className="hover:text-foreground">{staff.full_name}</Link>
          <span>/</span>
          <span className="text-foreground font-semibold">Edit</span>
        </div>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-foreground">Edit Staff Profile</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              Update personal and employment details for {staff.full_name}.
            </p>
          </div>
          <div className="font-mono text-xs px-2.5 py-1 bg-muted border border-border rounded font-bold text-foreground">
            {staff.employee_id}
          </div>
        </div>
      </div>

      {errorMessage && <Alert variant="danger">{errorMessage}</Alert>}

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="bg-background p-6 rounded-xl border border-border shadow-xs space-y-4">
          <h2 className="text-base font-bold text-foreground border-b border-border pb-2">
            Institutional Employment Information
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
              <label className="block text-sm font-medium text-foreground mb-1">Designation</label>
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
              label="Qualification"
              value={form.qualification}
              onChange={(e) => setForm({ ...form, qualification: e.target.value })}
            />
            <Input
              label="Experience"
              value={form.experience}
              onChange={(e) => setForm({ ...form, experience: e.target.value })}
            />
          </div>
        </div>

        <div className="bg-background p-6 rounded-xl border border-border shadow-xs space-y-4">
          <h2 className="text-base font-bold text-foreground border-b border-border pb-2">
            Personal & Contact Details
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="md:col-span-2">
              <Input
                label="Full Legal Name"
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
                label="Mobile Number"
                value={form.mobile_number}
                onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
                required
              />
            </div>

            <div>
              <Input
                label="Email Address"
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Address</label>
            <textarea
              rows={2}
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">Profile Photo</label>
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
                value={form.emergency_contact_name}
                onChange={(e) => setForm({ ...form, emergency_contact_name: e.target.value })}
              />
              <Input
                label="Emergency Contact Number"
                value={form.emergency_contact_number}
                onChange={(e) => setForm({ ...form, emergency_contact_number: e.target.value })}
              />
            </div>
          </div>
        </div>

        <div className="flex items-center justify-end gap-3">
          <Button type="button" variant="secondary" onClick={() => navigate(`/staff/${id}`)}>
            Cancel
          </Button>
          <Button type="submit" disabled={updateMutation.isPending}>
            {updateMutation.isPending ? 'Saving...' : 'Save Profile Changes'}
          </Button>
        </div>
      </form>
    </div>
  )
}

export default function StaffEditPage() {
  const { id } = useParams()
  const { data: staff, isLoading } = useQuery({
    queryKey: ['staff-detail', id],
    queryFn: () => staffApi.getStaffMember(id),
  })

  if (isLoading) {
    return <div className="py-16 text-center text-muted-foreground">Loading staff data...</div>
  }

  if (!staff) {
    return <div className="py-16 text-center text-muted-foreground">Staff record not found.</div>
  }

  return <StaffEditForm staff={staff} id={id} />
}
