import React, { useState, useEffect } from 'react'
import Modal from '../../../components/ui/Modal'
import { admissionsApi } from '../api/admissionsApi'

const SOURCE_OPTIONS = [
  { value: 'WALK_IN', label: 'Walk-in' },
  { value: 'PHONE', label: 'Phone Call' },
  { value: 'WEBSITE', label: 'Website Form' },
  { value: 'REFERRAL', label: 'Referral' },
  { value: 'OTHER', label: 'Other' },
]

const STATUS_OPTIONS = [
  { value: 'NEW', label: 'New' },
  { value: 'CONTACTED', label: 'Contacted' },
  { value: 'FOLLOW_UP_REQUIRED', label: 'Follow-up Required' },
  { value: 'APPLICATION_SUBMITTED', label: 'Application Submitted' },
  { value: 'CLOSED', label: 'Closed' },
]

export function EnquiryModal({ isOpen, onClose, enquiry = null, academicYears = [], classGrades = [], onSaved }) {
  const [formData, setFormData] = useState({
    student_name: '',
    parent_name: '',
    contact_number: '',
    email: '',
    academic_year: '',
    requested_class: '',
    enquiry_source: 'WALK_IN',
    enquiry_date: new Date().toISOString().slice(0, 10),
    follow_up_date: '',
    remarks: '',
    status: 'NEW',
  })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (enquiry) {
      setFormData({
        student_name: enquiry.student_name || '',
        parent_name: enquiry.parent_name || '',
        contact_number: enquiry.contact_number || '',
        email: enquiry.email || '',
        academic_year: enquiry.academic_year || '',
        requested_class: enquiry.requested_class || '',
        enquiry_source: enquiry.enquiry_source || 'WALK_IN',
        enquiry_date: enquiry.enquiry_date || new Date().toISOString().slice(0, 10),
        follow_up_date: enquiry.follow_up_date || '',
        remarks: enquiry.remarks || '',
        status: enquiry.status || 'NEW',
      })
    } else {
      setFormData({
        student_name: '',
        parent_name: '',
        contact_number: '',
        email: '',
        academic_year: academicYears[0]?.id || '',
        requested_class: classGrades[0]?.id || '',
        enquiry_source: 'WALK_IN',
        enquiry_date: new Date().toISOString().slice(0, 10),
        follow_up_date: '',
        remarks: '',
        status: 'NEW',
      })
    }
    setError(null)
  }, [enquiry, isOpen, academicYears, classGrades])

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData((prev) => ({ ...prev, [name]: value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setSaving(true)

    try {
      const payload = {
        ...formData,
        follow_up_date: formData.follow_up_date || null,
      }
      if (enquiry) {
        await admissionsApi.updateEnquiry(enquiry.id, payload)
      } else {
        await admissionsApi.createEnquiry(payload)
      }
      onSaved()
      onClose()
    } catch (err) {
      console.error('Error saving enquiry:', err)
      const data = err.response?.data
      if (data && typeof data === 'object') {
        const msg = Object.entries(data)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
          .join('\n')
        setError(msg)
      } else {
        setError('Failed to save enquiry. Please check your inputs.')
      }
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={enquiry ? `Edit Enquiry (${enquiry.enquiry_number})` : 'New Admission Enquiry'}
      maxWidth="max-w-xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-lg whitespace-pre-line">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Prospective Student Name *
            </label>
            <input
              type="text"
              name="student_name"
              required
              value={formData.student_name}
              onChange={handleChange}
              placeholder="e.g. Aarav Mehta"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Parent / Guardian Name *
            </label>
            <input
              type="text"
              name="parent_name"
              required
              value={formData.parent_name}
              onChange={handleChange}
              placeholder="e.g. Suresh Mehta"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Contact Phone / Mobile *
            </label>
            <input
              type="text"
              name="contact_number"
              required
              value={formData.contact_number}
              onChange={handleChange}
              placeholder="e.g. 9876543210"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Email Address
            </label>
            <input
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              placeholder="e.g. suresh@example.com"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Academic Year *
            </label>
            <select
              name="academic_year"
              required
              value={formData.academic_year}
              onChange={handleChange}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            >
              <option value="">Select Academic Year</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Current)' : ''}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Target Class Grade *
            </label>
            <select
              name="requested_class"
              required
              value={formData.requested_class}
              onChange={handleChange}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            >
              <option value="">Select Class Grade</option>
              {classGrades.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Enquiry Source
            </label>
            <select
              name="enquiry_source"
              value={formData.enquiry_source}
              onChange={handleChange}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            >
              {SOURCE_OPTIONS.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Enquiry Date
            </label>
            <input
              type="date"
              name="enquiry_date"
              value={formData.enquiry_date}
              onChange={handleChange}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Status
            </label>
            <select
              name="status"
              value={formData.status}
              onChange={handleChange}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            >
              {STATUS_OPTIONS.map((st) => (
                <option key={st.value} value={st.value}>
                  {st.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Follow-up Date
            </label>
            <input
              type="date"
              name="follow_up_date"
              value={formData.follow_up_date}
              onChange={handleChange}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Discussion Summary & Remarks
          </label>
          <textarea
            rows={3}
            name="remarks"
            value={formData.remarks}
            onChange={handleChange}
            placeholder="Parent query details, transport needs, past performance..."
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
          />
        </div>

        <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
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
            {saving ? 'Saving...' : enquiry ? 'Update Enquiry' : 'Create Enquiry'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

export default EnquiryModal
