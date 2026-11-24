import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import admissionsApi from '../api/admissionsApi'

const ALLOWED_EXTENSIONS = ['.pdf', '.png', '.jpg', '.jpeg', '.webp']
const MAX_FILE_SIZE = 5 * 1024 * 1024 // 5MB

export default function PublicApplicationPage() {
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [options, setOptions] = useState(null)
  const [errorMessage, setErrorMessage] = useState('')
  const [submittedData, setSubmittedData] = useState(null)
  const [copied, setCopied] = useState(false)

  // Form Fields State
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
    academic_year: '',
    requested_class: '',
    admission_category: 'GENERAL',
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
    hp_field: '', // Honeypot
    declaration: false,
  })

  // Document Files State
  const [files, setFiles] = useState({
    BIRTH_CERTIFICATE: null,
    PHOTO: null,
    PREVIOUS_MARKSHEET: null,
    ADDRESS_PROOF: null,
  })

  useEffect(() => {
    loadOptions()
  }, [])

  const loadOptions = async () => {
    try {
      setLoading(true)
      const data = await admissionsApi.getPublicOptions()
      setOptions(data)
      if (data.academic_years && data.academic_years.length > 0) {
        const activeYear = data.academic_years.find((y) => y.is_active) || data.academic_years[0]
        setFormData((prev) => ({
          ...prev,
          academic_year: activeYear.id,
          requested_class: data.classes?.[0]?.id || '',
        }))
      }
    } catch (err) {
      console.error('Failed to load options:', err)
      setErrorMessage('Unable to load admission options. Please refresh or try again later.')
    } finally {
      setLoading(false)
    }
  }

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setFormData((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
  }

  const handleFileChange = (docType, e) => {
    const file = e.target.files[0]
    if (!file) return

    // Validate size
    if (file.size > MAX_FILE_SIZE) {
      alert(`File size exceeds 5MB limit (${(file.size / (1024 * 1024)).toFixed(2)} MB).`)
      e.target.value = ''
      return
    }

    // Validate extension
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      alert(`Unsupported file format '${ext}'. Allowed: ${ALLOWED_EXTENSIONS.join(', ')}`)
      e.target.value = ''
      return
    }

    setFiles((prev) => ({ ...prev, [docType]: file }))
  }

  const removeFile = (docType) => {
    setFiles((prev) => ({ ...prev, [docType]: null }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorMessage('')

    // Basic Validations
    if (!formData.first_name.trim() || !formData.last_name.trim()) {
      setErrorMessage('Please provide the applicant student first and last name.')
      return
    }
    if (!formData.date_of_birth) {
      setErrorMessage('Please provide the applicant date of birth.')
      return
    }
    if (!formData.academic_year) {
      setErrorMessage('Please select an academic year session.')
      return
    }
    if (!formData.requested_class) {
      setErrorMessage('Please select the grade/class requested.')
      return
    }
    if (!formData.primary_guardian_name.trim() || !formData.primary_guardian_phone.trim()) {
      setErrorMessage('Primary guardian name and contact telephone are required.')
      return
    }
    if (!formData.declaration) {
      setErrorMessage('Please check the declaration box before submitting your application.')
      return
    }

    try {
      setSubmitting(true)

      const payload = new FormData()
      Object.keys(formData).forEach((key) => {
        if (key !== 'declaration') {
          payload.append(key, formData[key] || '')
        }
      })

      // Append uploaded documents
      Object.entries(files).forEach(([docType, file]) => {
        if (file) {
          payload.append(`document_${docType}`, file)
        }
      })

      const res = await admissionsApi.submitPublicApplication(payload)
      setSubmittedData(res)
    } catch (err) {
      console.error('Application submission error:', err)
      const data = err.response?.data
      if (data?.error) {
        setErrorMessage(data.error)
      } else if (data?.duplicate) {
        setErrorMessage(Array.isArray(data.duplicate) ? data.duplicate[0] : data.duplicate)
      } else if (typeof data === 'object') {
        const firstKey = Object.keys(data)[0]
        const firstVal = data[firstKey]
        const msg = Array.isArray(firstVal) ? firstVal[0] : firstVal
        setErrorMessage(`${firstKey.replace(/_/g, ' ')}: ${msg}`)
      } else {
        setErrorMessage('Failed to submit application. Please check your inputs and try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  const copyApplicationNumber = () => {
    if (submittedData?.application_number) {
      navigator.clipboard.writeText(submittedData.application_number)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    }
  }

  const resetForm = () => {
    setSubmittedData(null)
    setFiles({
      BIRTH_CERTIFICATE: null,
      PHOTO: null,
      PREVIOUS_MARKSHEET: null,
      ADDRESS_PROOF: null,
    })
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
      academic_year: options?.academic_years?.[0]?.id || '',
      requested_class: options?.classes?.[0]?.id || '',
      admission_category: 'GENERAL',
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
      hp_field: '',
      declaration: false,
    })
  }

  const school = options?.school_profile || {}

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-indigo-50/20 to-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-3xl mx-auto">
        {/* School Branding Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center h-16 w-16 rounded-2xl bg-indigo-600 text-white font-bold text-2xl shadow-lg shadow-indigo-200 mb-4">
            {school.name ? school.name.charAt(0) : 'S'}
          </div>
          <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
            {school.name || 'School ERP Admissions'}
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            {school.address ? `${school.address} • Tel: ${school.contact_number}` : 'Official Admission Application Portal'}
          </p>
          <div className="mt-3 flex justify-center items-center space-x-3 text-xs">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full font-medium bg-emerald-100 text-emerald-800">
              Direct Application Form
            </span>
            <Link
              to="/admissions/enquiry"
              className="text-indigo-600 hover:text-indigo-800 font-semibold underline underline-offset-2"
            >
              Just Inquiring? Submit Enquiry Form &rarr;
            </Link>
          </div>
        </div>

        {/* Success Confirmation Card */}
        {submittedData ? (
          <div className="bg-white rounded-3xl shadow-xl border border-emerald-100 p-8 text-center space-y-6 animate-fade-in">
            <div className="h-16 w-16 bg-emerald-100 text-emerald-600 rounded-2xl mx-auto flex items-center justify-center">
              <svg className="w-9 h-9" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
              </svg>
            </div>

            <div>
              <span className="text-xs uppercase tracking-widest font-bold text-emerald-600">
                Application Submitted Successfully
              </span>
              <h2 className="text-2xl font-bold text-slate-900 mt-1">
                Thank You, {submittedData.applicant_full_name}!
              </h2>
              <p className="text-sm text-slate-600 mt-2 max-w-md mx-auto">
                {submittedData.message ||
                  'Your application has been received and queued for review by the school administration.'}
              </p>
            </div>

            {/* Application Reference Number Box */}
            <div className="bg-slate-50 border border-slate-200 rounded-2xl p-5 max-w-md mx-auto text-center">
              <span className="text-xs font-semibold uppercase text-slate-500 tracking-wider">
                Application Reference Number
              </span>
              <div className="text-3xl font-extrabold text-indigo-600 tracking-tight mt-1 font-mono">
                {submittedData.application_number}
              </div>
              <p className="text-xs text-slate-500 mt-1">
                Status: <span className="font-semibold text-amber-600 uppercase">Submitted / Under Review</span>
              </p>
              <div className="mt-3">
                <button
                  type="button"
                  onClick={copyApplicationNumber}
                  className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-semibold rounded-lg shadow-2xs transition"
                >
                  <svg className="w-4 h-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                    />
                  </svg>
                  <span>{copied ? 'Copied to Clipboard!' : 'Copy Application Number'}</span>
                </button>
              </div>
            </div>

            {/* Submission Summary */}
            <div className="bg-slate-50/50 border border-slate-100 rounded-xl p-4 max-w-md mx-auto text-left text-xs space-y-2 text-slate-600">
              <div className="flex justify-between">
                <span className="text-slate-400">Class Applied:</span>
                <span className="font-semibold text-slate-800">{submittedData.requested_class_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Academic Year:</span>
                <span className="font-semibold text-slate-800">{submittedData.academic_year_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Attached Documents:</span>
                <span className="font-semibold text-slate-800">
                  {submittedData.uploaded_documents_count || 0} file(s) uploaded
                </span>
              </div>
            </div>

            <div className="border-t border-slate-100 pt-6">
              <button
                type="button"
                onClick={resetForm}
                className="px-6 py-2.5 rounded-xl border border-slate-300 text-slate-700 text-sm font-semibold hover:bg-slate-50 transition"
              >
                Submit Another Application
              </button>
            </div>
          </div>
        ) : (
          /* Application Form */
          <div className="bg-white rounded-3xl shadow-xl border border-slate-200/80 p-6 sm:p-10">
            <div className="mb-6 pb-6 border-b border-slate-100">
              <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Admission Application Form</h2>
              <p className="text-xs text-slate-500 mt-1">
                Please complete all required fields (<span className="text-rose-500">*</span>) and upload supporting documents.
              </p>
            </div>

            {errorMessage && (
              <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700 flex items-start space-x-3">
                <svg className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span>{errorMessage}</span>
              </div>
            )}

            {loading ? (
              <div className="py-16 text-center text-slate-500 space-y-3">
                <div className="w-8 h-8 border-3 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto" />
                <p className="text-sm">Loading application form...</p>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-8">
                {/* Honeypot field */}
                <div className="hidden" aria-hidden="true">
                  <input
                    type="text"
                    name="hp_field"
                    tabIndex="-1"
                    autoComplete="off"
                    value={formData.hp_field}
                    onChange={handleChange}
                  />
                </div>

                {/* Section 1: Academic Target */}
                <div className="space-y-4">
                  <div className="flex items-center space-x-2 text-indigo-600 font-bold text-sm uppercase tracking-wider">
                    <span className="w-6 h-6 rounded-full bg-indigo-100 flex items-center justify-center text-xs">1</span>
                    <span>Academic Placement & Category</span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Academic Year <span className="text-rose-500">*</span>
                      </label>
                      <select
                        name="academic_year"
                        required
                        value={formData.academic_year}
                        onChange={handleChange}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      >
                        {options?.academic_years?.map((y) => (
                          <option key={y.id} value={y.id}>
                            {y.name} {y.is_active ? '(Active)' : ''}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Requested Class <span className="text-rose-500">*</span>
                      </label>
                      <select
                        name="requested_class"
                        required
                        value={formData.requested_class}
                        onChange={handleChange}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      >
                        {options?.classes?.map((c) => (
                          <option key={c.id} value={c.id}>
                            {c.name}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Admission Category
                      </label>
                      <select
                        name="admission_category"
                        value={formData.admission_category}
                        onChange={handleChange}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      >
                        {options?.admission_categories?.map((cat) => (
                          <option key={cat.value} value={cat.value}>
                            {cat.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                </div>

                {/* Section 2: Student Demographic Details */}
                <div className="space-y-4 pt-4 border-t border-slate-100">
                  <div className="flex items-center space-x-2 text-indigo-600 font-bold text-sm uppercase tracking-wider">
                    <span className="w-6 h-6 rounded-full bg-indigo-100 flex items-center justify-center text-xs">2</span>
                    <span>Student Information</span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        First Name <span className="text-rose-500">*</span>
                      </label>
                      <input
                        type="text"
                        name="first_name"
                        required
                        value={formData.first_name}
                        onChange={handleChange}
                        placeholder="e.g. Aarav"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Middle Name
                      </label>
                      <input
                        type="text"
                        name="middle_name"
                        value={formData.middle_name}
                        onChange={handleChange}
                        placeholder="e.g. Kumar"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Last Name <span className="text-rose-500">*</span>
                      </label>
                      <input
                        type="text"
                        name="last_name"
                        required
                        value={formData.last_name}
                        onChange={handleChange}
                        placeholder="e.g. Sharma"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Date of Birth <span className="text-rose-500">*</span>
                      </label>
                      <input
                        type="date"
                        name="date_of_birth"
                        required
                        value={formData.date_of_birth}
                        onChange={handleChange}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Gender <span className="text-rose-500">*</span>
                      </label>
                      <select
                        name="gender"
                        value={formData.gender}
                        onChange={handleChange}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      >
                        {options?.gender_choices?.map((g) => (
                          <option key={g.value} value={g.value}>
                            {g.label}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Blood Group
                      </label>
                      <select
                        name="blood_group"
                        value={formData.blood_group}
                        onChange={handleChange}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      >
                        {options?.blood_group_choices?.map((bg) => (
                          <option key={bg.value} value={bg.value}>
                            {bg.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {/* Address */}
                  <div className="space-y-3 pt-2">
                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Residential Address
                      </label>
                      <input
                        type="text"
                        name="address_line1"
                        value={formData.address_line1}
                        onChange={handleChange}
                        placeholder="House / Flat No., Building, Street"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                      <div>
                        <input
                          type="text"
                          name="city"
                          value={formData.city}
                          onChange={handleChange}
                          placeholder="City"
                          className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                        />
                      </div>
                      <div>
                        <input
                          type="text"
                          name="state"
                          value={formData.state}
                          onChange={handleChange}
                          placeholder="State"
                          className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                        />
                      </div>
                      <div>
                        <input
                          type="text"
                          name="postal_code"
                          value={formData.postal_code}
                          onChange={handleChange}
                          placeholder="PIN / Postal Code"
                          className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Previous Schooling */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Previous School Attended (If any)
                      </label>
                      <input
                        type="text"
                        name="previous_school"
                        value={formData.previous_school}
                        onChange={handleChange}
                        placeholder="e.g. St. Xavier's Academy"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Last Class / Grade Passed
                      </label>
                      <input
                        type="text"
                        name="previous_class"
                        value={formData.previous_class}
                        onChange={handleChange}
                        placeholder="e.g. UKG / Class 1"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>
                  </div>
                </div>

                {/* Section 3: Parent & Guardian Details */}
                <div className="space-y-4 pt-4 border-t border-slate-100">
                  <div className="flex items-center space-x-2 text-indigo-600 font-bold text-sm uppercase tracking-wider">
                    <span className="w-6 h-6 rounded-full bg-indigo-100 flex items-center justify-center text-xs">3</span>
                    <span>Parent / Guardian Information</span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Primary Guardian Full Name <span className="text-rose-500">*</span>
                      </label>
                      <input
                        type="text"
                        name="primary_guardian_name"
                        required
                        value={formData.primary_guardian_name}
                        onChange={handleChange}
                        placeholder="e.g. Vikram Sharma"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Relationship to Student <span className="text-rose-500">*</span>
                      </label>
                      <select
                        name="primary_guardian_relation"
                        value={formData.primary_guardian_relation}
                        onChange={handleChange}
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      >
                        {options?.guardian_relation_choices?.map((rel) => (
                          <option key={rel.value} value={rel.value}>
                            {rel.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Mobile Telephone <span className="text-rose-500">*</span>
                      </label>
                      <input
                        type="tel"
                        name="primary_guardian_phone"
                        required
                        value={formData.primary_guardian_phone}
                        onChange={handleChange}
                        placeholder="e.g. 9876543210"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Email Address
                      </label>
                      <input
                        type="email"
                        name="primary_guardian_email"
                        value={formData.primary_guardian_email}
                        onChange={handleChange}
                        placeholder="e.g. vikram@example.com"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold uppercase text-slate-700 mb-1.5">
                        Occupation
                      </label>
                      <input
                        type="text"
                        name="primary_guardian_occupation"
                        value={formData.primary_guardian_occupation}
                        onChange={handleChange}
                        placeholder="e.g. Software Engineer"
                        className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                      />
                    </div>
                  </div>

                  {/* Secondary Guardian (Optional) */}
                  <div className="pt-2">
                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
                      Secondary Guardian (Mother / Other — Optional)
                    </p>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                      <div>
                        <input
                          type="text"
                          name="secondary_guardian_name"
                          value={formData.secondary_guardian_name}
                          onChange={handleChange}
                          placeholder="Secondary Guardian Name"
                          className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                        />
                      </div>
                      <div>
                        <input
                          type="text"
                          name="secondary_guardian_relation"
                          value={formData.secondary_guardian_relation}
                          onChange={handleChange}
                          placeholder="Relation (e.g. Mother)"
                          className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                        />
                      </div>
                      <div>
                        <input
                          type="tel"
                          name="secondary_guardian_phone"
                          value={formData.secondary_guardian_phone}
                          onChange={handleChange}
                          placeholder="Contact Phone"
                          className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600"
                        />
                      </div>
                    </div>
                  </div>
                </div>

                {/* Section 4: Document Uploads */}
                <div className="space-y-4 pt-4 border-t border-slate-100">
                  <div className="flex items-center space-x-2 text-indigo-600 font-bold text-sm uppercase tracking-wider">
                    <span className="w-6 h-6 rounded-full bg-indigo-100 flex items-center justify-center text-xs">4</span>
                    <span>Upload Supporting Documents</span>
                  </div>
                  <p className="text-xs text-slate-500">
                    Supported formats: PDF, PNG, JPG, JPEG (Max 5MB each). Documents can also be submitted offline if unavailable.
                  </p>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {/* Birth Certificate */}
                    <div className="p-4 rounded-xl border border-dashed border-slate-300 bg-slate-50/50 hover:bg-slate-50 transition">
                      <div className="flex justify-between items-center mb-1.5">
                        <span className="text-xs font-semibold text-slate-800">Birth Certificate</span>
                        <span className="text-[10px] text-slate-400">PDF / Image</span>
                      </div>
                      {files.BIRTH_CERTIFICATE ? (
                        <div className="flex items-center justify-between bg-white px-3 py-1.5 rounded-lg border border-slate-200 text-xs">
                          <span className="truncate max-w-[180px] font-medium text-slate-700">
                            {files.BIRTH_CERTIFICATE.name}
                          </span>
                          <button
                            type="button"
                            onClick={() => removeFile('BIRTH_CERTIFICATE')}
                            className="text-rose-500 hover:text-rose-700 text-xs font-bold ml-2"
                          >
                            Remove
                          </button>
                        </div>
                      ) : (
                        <input
                          type="file"
                          accept=".pdf,.png,.jpg,.jpeg,.webp"
                          onChange={(e) => handleFileChange('BIRTH_CERTIFICATE', e)}
                          className="text-xs text-slate-500 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer"
                        />
                      )}
                    </div>

                    {/* Applicant Photo */}
                    <div className="p-4 rounded-xl border border-dashed border-slate-300 bg-slate-50/50 hover:bg-slate-50 transition">
                      <div className="flex justify-between items-center mb-1.5">
                        <span className="text-xs font-semibold text-slate-800">Applicant Photo</span>
                        <span className="text-[10px] text-slate-400">PNG / JPG</span>
                      </div>
                      {files.PHOTO ? (
                        <div className="flex items-center justify-between bg-white px-3 py-1.5 rounded-lg border border-slate-200 text-xs">
                          <span className="truncate max-w-[180px] font-medium text-slate-700">
                            {files.PHOTO.name}
                          </span>
                          <button
                            type="button"
                            onClick={() => removeFile('PHOTO')}
                            className="text-rose-500 hover:text-rose-700 text-xs font-bold ml-2"
                          >
                            Remove
                          </button>
                        </div>
                      ) : (
                        <input
                          type="file"
                          accept=".png,.jpg,.jpeg,.webp"
                          onChange={(e) => handleFileChange('PHOTO', e)}
                          className="text-xs text-slate-500 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer"
                        />
                      )}
                    </div>

                    {/* Previous Marksheet */}
                    <div className="p-4 rounded-xl border border-dashed border-slate-300 bg-slate-50/50 hover:bg-slate-50 transition">
                      <div className="flex justify-between items-center mb-1.5">
                        <span className="text-xs font-semibold text-slate-800">Previous Marksheet / TC</span>
                        <span className="text-[10px] text-slate-400">PDF / Image</span>
                      </div>
                      {files.PREVIOUS_MARKSHEET ? (
                        <div className="flex items-center justify-between bg-white px-3 py-1.5 rounded-lg border border-slate-200 text-xs">
                          <span className="truncate max-w-[180px] font-medium text-slate-700">
                            {files.PREVIOUS_MARKSHEET.name}
                          </span>
                          <button
                            type="button"
                            onClick={() => removeFile('PREVIOUS_MARKSHEET')}
                            className="text-rose-500 hover:text-rose-700 text-xs font-bold ml-2"
                          >
                            Remove
                          </button>
                        </div>
                      ) : (
                        <input
                          type="file"
                          accept=".pdf,.png,.jpg,.jpeg,.webp"
                          onChange={(e) => handleFileChange('PREVIOUS_MARKSHEET', e)}
                          className="text-xs text-slate-500 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer"
                        />
                      )}
                    </div>

                    {/* Address Proof */}
                    <div className="p-4 rounded-xl border border-dashed border-slate-300 bg-slate-50/50 hover:bg-slate-50 transition">
                      <div className="flex justify-between items-center mb-1.5">
                        <span className="text-xs font-semibold text-slate-800">Address Proof / Aadhaar</span>
                        <span className="text-[10px] text-slate-400">PDF / Image</span>
                      </div>
                      {files.ADDRESS_PROOF ? (
                        <div className="flex items-center justify-between bg-white px-3 py-1.5 rounded-lg border border-slate-200 text-xs">
                          <span className="truncate max-w-[180px] font-medium text-slate-700">
                            {files.ADDRESS_PROOF.name}
                          </span>
                          <button
                            type="button"
                            onClick={() => removeFile('ADDRESS_PROOF')}
                            className="text-rose-500 hover:text-rose-700 text-xs font-bold ml-2"
                          >
                            Remove
                          </button>
                        </div>
                      ) : (
                        <input
                          type="file"
                          accept=".pdf,.png,.jpg,.jpeg,.webp"
                          onChange={(e) => handleFileChange('ADDRESS_PROOF', e)}
                          className="text-xs text-slate-500 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer"
                        />
                      )}
                    </div>
                  </div>
                </div>

                {/* Section 5: Declaration & Submit */}
                <div className="pt-4 border-t border-slate-100 space-y-4">
                  <div className="flex items-start space-x-3">
                    <input
                      type="checkbox"
                      id="declaration"
                      name="declaration"
                      required
                      checked={formData.declaration}
                      onChange={handleChange}
                      className="mt-1 h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                    />
                    <label htmlFor="declaration" className="text-xs text-slate-600 leading-relaxed cursor-pointer">
                      I declare that all information, demographics, and documents provided in this application are accurate and genuine. I understand that false or misleading information may lead to rejection or cancellation of admission.
                    </label>
                  </div>

                  <button
                    type="submit"
                    disabled={submitting}
                    className="w-full py-3 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 active:bg-indigo-800 text-white font-semibold text-sm shadow-md shadow-indigo-200 transition flex items-center justify-center space-x-2 disabled:opacity-50"
                  >
                    {submitting ? (
                      <>
                        <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                        <span>Submitting Application & Uploading Documents...</span>
                      </>
                    ) : (
                      <>
                        <span>Submit Admission Application</span>
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                        </svg>
                      </>
                    )}
                  </button>
                </div>
              </form>
            )}
          </div>
        )}

        {/* Footer */}
        <div className="mt-8 text-center text-xs text-slate-500">
          <p>&copy; {new Date().getFullYear()} {school.name || 'School ERP'}. All rights reserved.</p>
          <p className="mt-1">
            Need assistance? Contact Admissions Office at{' '}
            <span className="font-semibold text-slate-700">{school.contact_number || school.email || 'the school'}</span>
          </p>
        </div>
      </div>
    </div>
  )
}
