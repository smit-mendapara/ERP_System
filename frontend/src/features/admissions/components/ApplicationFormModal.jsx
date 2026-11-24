import React, { useState, useEffect } from 'react'
import Modal from '../../../components/ui/Modal'
import { admissionsApi } from '../api/admissionsApi'

const GENDER_OPTIONS = [
  { value: 'MALE', label: 'Male' },
  { value: 'FEMALE', label: 'Female' },
  { value: 'OTHER', label: 'Other' },
  { value: 'NOT_SPECIFIED', label: 'Not Specified' },
]

const BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'UNKNOWN']

const CATEGORY_OPTIONS = [
  { value: 'GENERAL', label: 'General' },
  { value: 'RTE', label: 'Right to Education (RTE)' },
  { value: 'MANAGEMENT', label: 'Management Quota' },
  { value: 'SIBLING', label: 'Sibling Preference' },
  { value: 'STAFF_CHILD', label: 'Staff Ward' },
  { value: 'OTHER', label: 'Other' },
]

const RELATION_OPTIONS = [
  { value: 'FATHER', label: 'Father' },
  { value: 'MOTHER', label: 'Mother' },
  { value: 'LEGAL_GUARDIAN', label: 'Legal Guardian' },
  { value: 'OTHER', label: 'Other' },
]

export function ApplicationFormModal({
  isOpen,
  onClose,
  application = null,
  academicYears = [],
  classGrades = [],
  onSaved,
}) {
  const [formData, setFormData] = useState({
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
    previous_school: '',
    previous_class: '',
    primary_guardian_name: '',
    primary_guardian_relation: 'FATHER',
    primary_guardian_phone: '',
    primary_guardian_email: '',
    primary_guardian_occupation: '',
    secondary_guardian_name: '',
    secondary_guardian_relation: '',
    secondary_guardian_phone: '',
    secondary_guardian_email: '',
    secondary_guardian_occupation: '',
    academic_year: '',
    requested_class: '',
    admission_category: 'GENERAL',
    internal_remarks: '',
  })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (application) {
      setFormData({
        first_name: application.first_name || '',
        middle_name: application.middle_name || '',
        last_name: application.last_name || '',
        date_of_birth: application.date_of_birth || '',
        gender: application.gender || 'NOT_SPECIFIED',
        blood_group: application.blood_group || 'UNKNOWN',
        email: application.email || '',
        mobile_number: application.mobile_number || '',
        address_line1: application.address_line1 || '',
        address_line2: application.address_line2 || '',
        city: application.city || '',
        state: application.state || '',
        postal_code: application.postal_code || '',
        previous_school: application.previous_school || '',
        previous_class: application.previous_class || '',
        primary_guardian_name: application.primary_guardian_name || '',
        primary_guardian_relation: application.primary_guardian_relation || 'FATHER',
        primary_guardian_phone: application.primary_guardian_phone || '',
        primary_guardian_email: application.primary_guardian_email || '',
        primary_guardian_occupation: application.primary_guardian_occupation || '',
        secondary_guardian_name: application.secondary_guardian_name || '',
        secondary_guardian_relation: application.secondary_guardian_relation || '',
        secondary_guardian_phone: application.secondary_guardian_phone || '',
        secondary_guardian_email: application.secondary_guardian_email || '',
        secondary_guardian_occupation: application.secondary_guardian_occupation || '',
        academic_year: application.academic_year || '',
        requested_class: application.requested_class || '',
        admission_category: application.admission_category || 'GENERAL',
        internal_remarks: application.internal_remarks || '',
      })
    } else {
      setFormData({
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
        previous_school: '',
        previous_class: '',
        primary_guardian_name: '',
        primary_guardian_relation: 'FATHER',
        primary_guardian_phone: '',
        primary_guardian_email: '',
        primary_guardian_occupation: '',
        secondary_guardian_name: '',
        secondary_guardian_relation: '',
        secondary_guardian_phone: '',
        secondary_guardian_email: '',
        secondary_guardian_occupation: '',
        academic_year: academicYears[0]?.id || '',
        requested_class: classGrades[0]?.id || '',
        admission_category: 'GENERAL',
        internal_remarks: '',
      })
    }
    setError(null)
  }, [application, isOpen, academicYears, classGrades])

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData((prev) => ({ ...prev, [name]: value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setSaving(true)

    try {
      if (application) {
        await admissionsApi.updateApplication(application.id, formData)
      } else {
        await admissionsApi.createApplication(formData)
      }
      onSaved()
      onClose()
    } catch (err) {
      console.error('Error saving application:', err)
      const data = err.response?.data
      if (data && typeof data === 'object') {
        const msg = Object.entries(data)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
          .join('\n')
        setError(msg)
      } else {
        setError('Failed to save application. Please verify all required fields.')
      }
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={application ? `Edit Application (${application.application_number})` : 'New Admission Application'}
      maxWidth="max-w-3xl"
    >
      <form onSubmit={handleSubmit} className="space-y-6 max-h-[75vh] overflow-y-auto px-1 pr-2">
        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-lg whitespace-pre-line">
            {error}
          </div>
        )}

        {/* Section 1: Target Placement */}
        <div>
          <h4 className="text-xs font-bold text-indigo-700 uppercase tracking-wider mb-2">
            Target Admission Placement
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 bg-slate-50 p-3 rounded-lg border border-slate-200">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Academic Year *</label>
              <select
                name="academic_year"
                required
                value={formData.academic_year}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              >
                <option value="">Select Academic Year</option>
                {academicYears.map((y) => (
                  <option key={y.id} value={y.id}>
                    {y.name} {y.is_active ? '(Active)' : ''}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Target Class Grade *</label>
              <select
                name="requested_class"
                required
                value={formData.requested_class}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              >
                <option value="">Select Grade</option>
                {classGrades.map((g) => (
                  <option key={g.id} value={g.id}>
                    {g.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Quota / Category</label>
              <select
                name="admission_category"
                value={formData.admission_category}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              >
                {CATEGORY_OPTIONS.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Section 2: Applicant Identity */}
        <div>
          <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
            Applicant Identity & Demographics
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">First Name *</label>
              <input
                type="text"
                name="first_name"
                required
                value={formData.first_name}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Middle Name</label>
              <input
                type="text"
                name="middle_name"
                value={formData.middle_name}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Last Name *</label>
              <input
                type="text"
                name="last_name"
                required
                value={formData.last_name}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Date of Birth *</label>
              <input
                type="date"
                name="date_of_birth"
                required
                value={formData.date_of_birth}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Gender</label>
              <select
                name="gender"
                value={formData.gender}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              >
                {GENDER_OPTIONS.map((g) => (
                  <option key={g.value} value={g.value}>{g.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Blood Group</label>
              <select
                name="blood_group"
                value={formData.blood_group}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              >
                {BLOOD_GROUPS.map((bg) => (
                  <option key={bg} value={bg}>{bg}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Student Contact Email</label>
              <input
                type="email"
                name="email"
                value={formData.email}
                onChange={handleChange}
                placeholder="Optional applicant email"
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Contact Phone</label>
              <input
                type="text"
                name="mobile_number"
                value={formData.mobile_number}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
          </div>
        </div>

        {/* Section 3: Prior Education */}
        <div>
          <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
            Prior Academic Background
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Previous School Attended</label>
              <input
                type="text"
                name="previous_school"
                value={formData.previous_school}
                onChange={handleChange}
                placeholder="e.g. St. Xavier's Convent School"
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Highest Class Completed</label>
              <input
                type="text"
                name="previous_class"
                value={formData.previous_class}
                onChange={handleChange}
                placeholder="e.g. Grade 4"
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
          </div>
        </div>

        {/* Section 4: Primary Guardian */}
        <div>
          <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
            Primary Parent / Guardian *
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 bg-slate-50 p-3 rounded-lg border border-slate-200">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Guardian Full Name *</label>
              <input
                type="text"
                name="primary_guardian_name"
                required
                value={formData.primary_guardian_name}
                onChange={handleChange}
                placeholder="Legal guardian name"
                className="w-full px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Relationship *</label>
              <select
                name="primary_guardian_relation"
                value={formData.primary_guardian_relation}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              >
                {RELATION_OPTIONS.map((r) => (
                  <option key={r.value} value={r.value}>{r.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Guardian Mobile *</label>
              <input
                type="text"
                name="primary_guardian_phone"
                required
                value={formData.primary_guardian_phone}
                onChange={handleChange}
                placeholder="10-digit mobile"
                className="w-full px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Guardian Email</label>
              <input
                type="email"
                name="primary_guardian_email"
                value={formData.primary_guardian_email}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Occupation / Employer</label>
              <input
                type="text"
                name="primary_guardian_occupation"
                value={formData.primary_guardian_occupation}
                onChange={handleChange}
                placeholder="e.g. Software Engineer at Infosys"
                className="w-full px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
          </div>
        </div>

        {/* Section 5: Residential Address */}
        <div>
          <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
            Residential Address
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Street Address</label>
              <input
                type="text"
                name="address_line1"
                value={formData.address_line1}
                onChange={handleChange}
                placeholder="House / Flat / Street"
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">City</label>
              <input
                type="text"
                name="city"
                value={formData.city}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">State</label>
              <input
                type="text"
                name="state"
                value={formData.state}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Postal / ZIP Code</label>
              <input
                type="text"
                name="postal_code"
                value={formData.postal_code}
                onChange={handleChange}
                className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>
          </div>
        </div>

        {/* Section 6: Internal Remarks */}
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Administrative Notes</label>
          <textarea
            rows={2}
            name="internal_remarks"
            value={formData.internal_remarks}
            onChange={handleChange}
            placeholder="Special considerations, concessions, referral details..."
            className="w-full px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
          />
        </div>

        <div className="flex justify-end gap-3 pt-4 border-t border-slate-200">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium border border-slate-300 bg-white text-slate-700 rounded-lg hover:bg-slate-50 transition cursor-pointer"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={saving}
            className="px-4 py-2 text-sm font-medium bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition cursor-pointer shadow-xs disabled:opacity-50"
          >
            {saving ? 'Saving...' : application ? 'Update Application' : 'Create Application'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

export default ApplicationFormModal
