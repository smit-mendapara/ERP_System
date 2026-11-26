import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import admissionsApi from '../api/admissionsApi'

import AppSelect from '@/components/ui/AppSelect'
export default function PublicEnquiryPage() {
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [options, setOptions] = useState(null)
  const [errorMessage, setErrorMessage] = useState('')
  const [submittedData, setSubmittedData] = useState(null)
  const [copied, setCopied] = useState(false)

  const [formData, setFormData] = useState({
    student_name: '',
    parent_name: '',
    contact_number: '',
    email: '',
    academic_year: '',
    requested_class: '',
    remarks: '',
    hp_field: '', // Honeypot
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
      console.error('Failed to load admission options:', err)
      setErrorMessage('Unable to load admission options. Please refresh or try again later.')
    } finally {
      setLoading(false)
    }
  }

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData((prev) => ({ ...prev, [name]: value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorMessage('')

    if (!formData.student_name.trim()) {
      setErrorMessage('Please enter the prospective student name.')
      return
    }
    if (!formData.parent_name.trim()) {
      setErrorMessage('Please enter the parent or guardian name.')
      return
    }
    if (!formData.contact_number.trim()) {
      setErrorMessage('Please enter a valid contact phone number.')
      return
    }
    if (!formData.academic_year) {
      setErrorMessage('Please select an interested academic year.')
      return
    }
    if (!formData.requested_class) {
      setErrorMessage('Please select the requested class/grade.')
      return
    }

    try {
      setSubmitting(true)
      const res = await admissionsApi.submitPublicEnquiry(formData)
      setSubmittedData(res)
    } catch (err) {
      console.error('Enquiry submission error:', err)
      const data = err.response?.data
      if (data?.error) {
        setErrorMessage(data.error)
      } else if (data?.student_name) {
        setErrorMessage(`Student Name: ${data.student_name[0]}`)
      } else if (data?.contact_number) {
        setErrorMessage(`Contact Number: ${data.contact_number[0]}`)
      } else if (data?.duplicate) {
        setErrorMessage(data.duplicate[0] || data.duplicate)
      } else {
        setErrorMessage('Failed to submit enquiry. Please verify the information and try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  const copyReference = () => {
    if (submittedData?.enquiry_number) {
      navigator.clipboard.writeText(submittedData.enquiry_number)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    }
  }

  const resetForm = () => {
    setSubmittedData(null)
    setFormData({
      student_name: '',
      parent_name: '',
      contact_number: '',
      email: '',
      academic_year: options?.academic_years?.[0]?.id || '',
      requested_class: options?.classes?.[0]?.id || '',
      remarks: '',
      hp_field: '',
    })
  }

  const school = options?.school_profile || {}

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-indigo-50/20 to-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-2xl mx-auto">
        {/* School Branding Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center h-16 w-16 rounded-2xl bg-primary text-white font-bold text-2xl shadow-lg shadow-indigo-200 mb-4">
            {school.name ? school.name.charAt(0) : 'S'}
          </div>
          <h1 className="text-3xl font-extrabold text-foreground tracking-tight">
            {school.name || 'School ERP Admissions'}
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">
            {school.address ? `${school.address} • Tel: ${school.contact_number}` : 'Official Admission Enquiry Portal'}
          </p>
          <div className="mt-3 flex justify-center items-center space-x-3 text-xs">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full font-medium bg-primary/15 text-primary">
              Admission Enquiries Open
            </span>
            <Link
              to="/admissions/apply"
              className="text-primary hover:text-primary font-semibold underline underline-offset-2"
            >
              Ready to Apply? Full Application Form &rarr;
            </Link>
          </div>
        </div>

        {/* Success Confirmation Card */}
        {submittedData ? (
          <div className="bg-background rounded-3xl shadow-xl border border-emerald-100 p-8 text-center space-y-6 animate-fade-in">
            <div className="h-16 w-16 bg-primary/15 text-primary rounded-2xl mx-auto flex items-center justify-center">
              <svg className="w-9 h-9" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
              </svg>
            </div>

            <div>
              <span className="text-xs uppercase tracking-widest font-bold text-primary">
                {submittedData.duplicate ? 'Enquiry Already Received' : 'Submission Successful'}
              </span>
              <h2 className="text-2xl font-bold text-foreground mt-1">
                {submittedData.duplicate ? 'We Have Your Record' : 'Enquiry Received!'}
              </h2>
              <p className="text-sm text-muted-foreground mt-2 max-w-md mx-auto">
                {submittedData.message ||
                  'Thank you for your interest! Our admissions office will review your enquiry and get back to you shortly.'}
              </p>
            </div>

            {/* Reference Number Box */}
            <div className="bg-muted/50 border border-border rounded-2xl p-5 max-w-md mx-auto text-center">
              <span className="text-xs font-semibold uppercase text-muted-foreground tracking-wider">
                Your Enquiry Reference Number
              </span>
              <div className="text-3xl font-extrabold text-primary tracking-tight mt-1 font-mono">
                {submittedData.enquiry_number}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                Please quote this reference number during all follow-ups with the admissions office.
              </p>
              <div className="mt-3">
                <button
                  type="button"
                  onClick={copyReference}
                  className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-background border border-border hover:bg-muted/50 text-foreground text-xs font-semibold rounded-lg shadow-2xs transition"
                >
                  <svg className="w-4 h-4 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                    />
                  </svg>
                  <span>{copied ? 'Copied to Clipboard!' : 'Copy Reference Number'}</span>
                </button>
              </div>
            </div>

            <div className="border-t border-border pt-6 flex flex-col sm:flex-row justify-center items-center gap-3">
              <button
                type="button"
                onClick={resetForm}
                className="w-full sm:w-auto px-5 py-2.5 rounded-xl border border-border text-foreground text-sm font-semibold hover:bg-muted/50 transition"
              >
                Submit Another Enquiry
              </button>
              <Link
                to="/admissions/apply"
                className="w-full sm:w-auto px-5 py-2.5 rounded-xl bg-primary hover:bg-primary/90 text-white text-sm font-semibold shadow-xs transition"
              >
                Proceed to Online Application &rarr;
              </Link>
            </div>
          </div>
        ) : (
          /* Enquiry Form */
          <div className="bg-background rounded-3xl shadow-xl border border-border/80 p-8 sm:p-10">
            <div className="mb-6 pb-6 border-b border-border">
              <h2 className="text-xl font-bold text-foreground">Prospective Student Enquiry</h2>
              <p className="text-xs text-muted-foreground mt-1">
                Fields marked with <span className="text-rose-500">*</span> are required.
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
              <div className="py-16 text-center text-muted-foreground space-y-3">
                <div className="w-8 h-8 border-3 border-primary border-t-transparent rounded-full animate-spin mx-auto" />
                <p className="text-sm">Loading admission configuration...</p>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-5">
                {/* Honeypot field for bot protection (hidden from humans) */}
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

                {/* Student Name */}
                <div>
                  <label className="block text-xs font-semibold uppercase text-foreground mb-1.5">
                    Student Full Name <span className="text-rose-500">*</span>
                  </label>
                  <input
                    type="text"
                    name="student_name"
                    required
                    value={formData.student_name}
                    onChange={handleChange}
                    placeholder="e.g. Aarav Mehta"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-border text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring/20 focus:border-primary transition"
                  />
                </div>

                {/* Parent / Guardian Name */}
                <div>
                  <label className="block text-xs font-semibold uppercase text-foreground mb-1.5">
                    Parent / Guardian Full Name <span className="text-rose-500">*</span>
                  </label>
                  <input
                    type="text"
                    name="parent_name"
                    required
                    value={formData.parent_name}
                    onChange={handleChange}
                    placeholder="e.g. Ramesh Mehta"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-border text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring/20 focus:border-primary transition"
                  />
                </div>

                {/* Contact Phone & Email */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold uppercase text-foreground mb-1.5">
                      Contact Telephone <span className="text-rose-500">*</span>
                    </label>
                    <input
                      type="tel"
                      name="contact_number"
                      required
                      value={formData.contact_number}
                      onChange={handleChange}
                      placeholder="e.g. 9876543210"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-border text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring/20 focus:border-primary transition"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold uppercase text-foreground mb-1.5">
                      Email Address (Optional)
                    </label>
                    <input
                      type="email"
                      name="email"
                      value={formData.email}
                      onChange={handleChange}
                      placeholder="e.g. ramesh@example.com"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-border text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring/20 focus:border-primary transition"
                    />
                  </div>
                </div>

                {/* Academic Year & Requested Grade */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold uppercase text-foreground mb-1.5">
                      Target Academic Year <span className="text-rose-500">*</span>
                    </label>
                    <AppSelect
                      name="academic_year"
                      required
                      value={formData.academic_year}
                      onChange={handleChange}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-border text-sm text-foreground bg-background focus:outline-hidden focus:ring-2 focus:ring-ring/20 focus:border-primary transition"
                    >
                      {options?.academic_years?.map((y) => (
                        <option key={y.id} value={y.id}>
                          {y.name} {y.is_active ? '(Current Session)' : ''}
                        </option>
                      ))}
                    </AppSelect>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold uppercase text-foreground mb-1.5">
                      Requested Class / Grade <span className="text-rose-500">*</span>
                    </label>
                    <AppSelect
                      name="requested_class"
                      required
                      value={formData.requested_class}
                      onChange={handleChange}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-border text-sm text-foreground bg-background focus:outline-hidden focus:ring-2 focus:ring-ring/20 focus:border-primary transition"
                    >
                      {options?.classes?.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.name}
                        </option>
                      ))}
                    </AppSelect>
                  </div>
                </div>

                {/* Remarks & Inquiries */}
                <div>
                  <label className="block text-xs font-semibold uppercase text-foreground mb-1.5">
                    Questions / Additional Notes (Optional)
                  </label>
                  <textarea
                    name="remarks"
                    rows={3}
                    value={formData.remarks}
                    onChange={handleChange}
                    placeholder="Mention any queries regarding curriculum, transport, timings, or previous schooling..."
                    className="w-full px-3.5 py-2.5 rounded-xl border border-border text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring/20 focus:border-primary transition"
                  />
                </div>

                {/* Submit Button */}
                <div className="pt-2">
                  <button
                    type="submit"
                    disabled={submitting}
                    className="w-full py-3 px-4 rounded-xl bg-primary hover:bg-primary/90 active:bg-indigo-800 text-white font-semibold text-sm shadow-md shadow-indigo-200 transition flex items-center justify-center space-x-2 disabled:opacity-50"
                  >
                    {submitting ? (
                      <>
                        <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                        <span>Submitting Enquiry...</span>
                      </>
                    ) : (
                      <>
                        <span>Submit Admission Enquiry</span>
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
        <div className="mt-8 text-center text-xs text-muted-foreground">
          <p>&copy; {new Date().getFullYear()} {school.name || 'School ERP'}. All rights reserved.</p>
          <p className="mt-1">
            Need urgent assistance? Contact Admissions Office at{' '}
            <span className="font-semibold text-foreground">{school.contact_number || school.email || 'the school'}</span>
          </p>
        </div>
      </div>
    </div>
  )
}
