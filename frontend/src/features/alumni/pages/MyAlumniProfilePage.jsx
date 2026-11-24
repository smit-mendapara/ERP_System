import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { alumniApi } from '../api/alumniApi'
import Badge from '../../../components/ui/Badge'

export default function MyAlumniProfilePage() {
  const [formData, setFormData] = useState({})
  const [isSaving, setIsSaving] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [successMsg, setSuccessMsg] = useState('')

  const { data: profile, isLoading, refetch } = useQuery({
    queryKey: ['portal-alumni-me'],
    queryFn: () => alumniApi.getPortalMe(),
  })

  useEffect(() => {
    if (profile) {
      setFormData({
        contact_mobile: profile.contact_mobile || '',
        contact_email: profile.contact_email || '',
        current_address: profile.current_address || '',
        current_city: profile.current_city || '',
        current_country: profile.current_country || '',
        higher_education_institution: profile.higher_education_institution || '',
        higher_education_degree: profile.higher_education_degree || '',
        higher_education_field: profile.higher_education_field || '',
        higher_education_year: profile.higher_education_year || '',
        occupation_title: profile.occupation_title || '',
        occupation_organisation: profile.occupation_organisation || '',
        linkedin_url: profile.linkedin_url || '',
        personal_website: profile.personal_website || '',
        bio: profile.bio || '',
        achievements: profile.achievements || '',
        hide_from_directory: profile.hide_from_directory || false,
      })
      setErrorMsg('')
    }
  }, [profile])

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setFormData((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorMsg('')
    setSuccessMsg('')
    try {
      setIsSaving(true)
      await alumniApi.updatePortalMe(formData)
      setSuccessMsg('Your alumni profile has been saved successfully!')
      refetch()
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || err.response?.data?.[0] || err.message || 'Failed to update profile.')
    } finally {
      setIsSaving(false)
    }
  }

  if (isLoading) {
    return <div className="p-12 text-center text-slate-400 text-sm">Loading your alumni profile...</div>
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Page Header */}
      <div className="border-b border-slate-200 pb-5">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">My Alumni Profile</h1>
        <p className="text-sm text-slate-500 mt-1">
          Keep your contact information, higher education, and career achievements up to date with your alma mater.
        </p>
      </div>

      {errorMsg && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl">
          {errorMsg}
        </div>
      )}

      {successMsg && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm rounded-xl">
          {successMsg}
        </div>
      )}

      {/* DNC Notice if flagged by administration */}
      {profile?.do_not_contact && (
        <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-800">
          <span className="font-bold">Administrative Notice:</span> &quot;Do Not Contact&quot; flag is currently active on your profile as set by school administration. You will not receive broadcast communications.
        </div>
      )}

      {/* Permanent Institutional Record Header Card */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs flex flex-col sm:flex-row items-center gap-6">
        <div className="w-20 h-20 rounded-full bg-indigo-50 text-indigo-700 flex items-center justify-center font-bold text-2xl overflow-hidden border-2 border-indigo-200 shrink-0">
          {profile?.photo_url ? (
            <img src={profile.photo_url} alt="" className="w-full h-full object-cover" />
          ) : (
            profile?.student_name?.charAt(0) || 'A'
          )}
        </div>

        <div className="space-y-1 text-center sm:text-left">
          <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
            <h2 className="text-xl font-extrabold text-slate-900">{profile?.student_name}</h2>
            <Badge variant="success">{profile?.batch_name}</Badge>
            {profile?.hide_from_directory && (
              <Badge variant="warning">Hidden from Directory</Badge>
            )}
          </div>
          <div className="text-xs text-slate-500 font-mono">
            Admission No: <span className="font-semibold text-slate-700">{profile?.admission_number}</span> | Class: {profile?.graduating_class_name} ({profile?.graduating_academic_year_name})
          </div>
          <div className="text-xs text-slate-400">
            Official student record verified by administration. Name and institutional identity cannot be altered.
          </div>
        </div>
      </div>

      {/* Self-Edit Form */}
      <form onSubmit={handleSubmit} className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs space-y-6">
        {/* Contact Information */}
        <div>
          <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider mb-3">
            Contact Information
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Email Address</label>
              <input
                type="email"
                name="contact_email"
                value={formData.contact_email}
                onChange={handleChange}
                placeholder="you@example.com"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Mobile / WhatsApp Number</label>
              <input
                type="text"
                name="contact_mobile"
                value={formData.contact_mobile}
                onChange={handleChange}
                placeholder="+91 98765 43210"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Current City</label>
              <input
                type="text"
                name="current_city"
                value={formData.current_city}
                onChange={handleChange}
                placeholder="e.g. Pune"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Current Country</label>
              <input
                type="text"
                name="current_country"
                value={formData.current_country}
                onChange={handleChange}
                placeholder="e.g. India"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block font-semibold text-slate-700 mb-1">Residential / Mailing Address</label>
              <input
                type="text"
                name="current_address"
                value={formData.current_address}
                onChange={handleChange}
                placeholder="Full address (optional)"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>
          </div>
        </div>

        {/* Higher Education */}
        <div className="pt-4 border-t border-slate-100">
          <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider mb-3">
            Higher Education
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">University / College / Institution</label>
              <input
                type="text"
                name="higher_education_institution"
                value={formData.higher_education_institution}
                onChange={handleChange}
                placeholder="e.g. Stanford University"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Degree Title</label>
              <input
                type="text"
                name="higher_education_degree"
                value={formData.higher_education_degree}
                onChange={handleChange}
                placeholder="e.g. B.Tech, MBBS, B.Com"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Field of Study / Major</label>
              <input
                type="text"
                name="higher_education_field"
                value={formData.higher_education_field}
                onChange={handleChange}
                placeholder="e.g. Computer Science, Economics"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Graduation Year</label>
              <input
                type="number"
                name="higher_education_year"
                value={formData.higher_education_year}
                onChange={handleChange}
                placeholder="e.g. 2030"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>
          </div>
        </div>

        {/* Professional Career */}
        <div className="pt-4 border-t border-slate-100">
          <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider mb-3">
            Career & Professional Life
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Job Title / Designation</label>
              <input
                type="text"
                name="occupation_title"
                value={formData.occupation_title}
                onChange={handleChange}
                placeholder="e.g. Product Manager"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Organisation / Company / Firm</label>
              <input
                type="text"
                name="occupation_organisation"
                value={formData.occupation_organisation}
                onChange={handleChange}
                placeholder="e.g. Microsoft"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">LinkedIn Profile</label>
              <input
                type="url"
                name="linkedin_url"
                value={formData.linkedin_url}
                onChange={handleChange}
                placeholder="https://www.linkedin.com/in/username"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Personal Website / Portfolio</label>
              <input
                type="url"
                name="personal_website"
                value={formData.personal_website}
                onChange={handleChange}
                placeholder="https://yourportfolio.com"
                className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>
          </div>
        </div>

        {/* Bio & Achievements */}
        <div className="pt-4 border-t border-slate-100 space-y-4 text-xs">
          <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
            About You & Achievements
          </h3>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Short Bio</label>
            <textarea
              rows={3}
              name="bio"
              value={formData.bio}
              onChange={handleChange}
              placeholder="Tell your alma mater and batchmates about your journey..."
              className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Key Achievements & Honors</label>
            <textarea
              rows={2}
              name="achievements"
              value={formData.achievements}
              onChange={handleChange}
              placeholder="Notable awards, publications, scholarships..."
              className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500"
            />
          </div>
        </div>

        {/* Directory Privacy */}
        <div className="pt-4 border-t border-slate-100">
          <label className="flex items-start gap-3 p-4 rounded-xl border border-slate-200 bg-slate-50/50 cursor-pointer hover:bg-slate-50 transition">
            <input
              type="checkbox"
              name="hide_from_directory"
              checked={formData.hide_from_directory}
              onChange={handleChange}
              className="mt-0.5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
            />
            <div>
              <span className="font-bold text-slate-800 text-xs block">
                Hide my profile from batchmate directory
              </span>
              <span className="text-[11px] text-slate-500">
                When checked, your fellow batchmates will not see your name, occupation, or contact details in &quot;My Batchmates&quot;. School administrators retain read access for institutional records.
              </span>
            </div>
          </label>
        </div>

        {/* Save Button */}
        <div className="pt-4 flex justify-end">
          <button
            type="submit"
            disabled={isSaving}
            className="px-6 py-2.5 bg-indigo-600 text-white font-semibold text-sm rounded-xl hover:bg-indigo-700 shadow-xs transition disabled:opacity-50"
          >
            {isSaving ? 'Saving Profile...' : 'Save Profile Changes'}
          </button>
        </div>
      </form>
    </div>
  )
}
