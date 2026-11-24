import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { alumniApi } from '../api/alumniApi'
import Badge from '../../../components/ui/Badge'

export default function AlumniDetailModal({ alumniId, isOpen, onClose, onUpdated, batches = [], isPrincipal = false }) {
  const [formData, setFormData] = useState({})
  const [isSaving, setIsSaving] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [successMsg, setSuccessMsg] = useState('')

  const { data: profile, isLoading, refetch } = useQuery({
    queryKey: ['alumni-detail', alumniId],
    queryFn: () => alumniApi.getAlumniDetail(alumniId),
    enabled: isOpen && Boolean(alumniId),
  })

  useEffect(() => {
    if (profile) {
      setFormData({
        batch: profile.batch,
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
        do_not_contact: profile.do_not_contact || false,
      })
      setErrorMsg('')
      setSuccessMsg('')
    }
  }, [profile])

  if (!isOpen) return null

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
      await alumniApi.updateAlumniProfile(alumniId, formData)
      setSuccessMsg('Alumni profile updated successfully.')
      refetch()
      if (onUpdated) onUpdated()
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || err.message || 'Failed to update profile.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs overflow-y-auto">
      <div className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[92vh] flex flex-col overflow-hidden border border-slate-100">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between bg-slate-50">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center font-bold text-lg overflow-hidden border border-indigo-200">
              {profile?.photo_url ? (
                <img src={profile.photo_url} alt="" className="w-full h-full object-cover" />
              ) : (
                profile?.student_name?.charAt(0) || 'A'
              )}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-lg font-bold text-slate-900">{profile?.student_name || 'Alumni Profile'}</h3>
                {profile?.do_not_contact && (
                  <Badge variant="danger">Do Not Contact</Badge>
                )}
                {profile?.hide_from_directory && (
                  <Badge variant="warning">Hidden from Directory</Badge>
                )}
              </div>
              <p className="text-xs text-slate-500 font-mono">
                Admission No: {profile?.admission_number} | Cohort: {profile?.batch_name}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 p-1.5 rounded-lg hover:bg-slate-200/50 transition"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Body */}
        <div className="p-6 overflow-y-auto space-y-6">
          {isLoading ? (
            <div className="p-12 text-center text-slate-400">Loading profile details...</div>
          ) : (
            <>
              {errorMsg && (
                <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl">
                  {errorMsg}
                </div>
              )}
              {successMsg && (
                <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm rounded-xl">
                  {successMsg}
                </div>
              )}

              {/* Read-Only Institutional Record */}
              <div className="bg-slate-50 p-4 rounded-xl border border-slate-200/80">
                <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
                  Institutional Record (Permanent)
                </h4>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div>
                    <span className="text-slate-400 block">Date of Birth</span>
                    <span className="font-semibold text-slate-700">{profile?.date_of_birth || 'N/A'}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Gender</span>
                    <span className="font-semibold text-slate-700">{profile?.gender || 'N/A'}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Blood Group</span>
                    <span className="font-semibold text-slate-700">{profile?.blood_group || 'N/A'}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Promoted On</span>
                    <span className="font-semibold text-slate-700">
                      {profile?.promoted_at ? profile.promoted_at.slice(0, 10) : 'N/A'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Issued Certificates */}
              <div>
                <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                  Issued School Certificates ({profile?.certificates?.length || 0})
                </h4>
                {profile?.certificates && profile.certificates.length > 0 ? (
                  <div className="border border-slate-200 rounded-xl overflow-hidden text-xs">
                    <table className="min-w-full divide-y divide-slate-200">
                      <thead className="bg-slate-50 text-slate-600">
                        <tr>
                          <th className="px-3 py-2 text-left font-semibold">Number</th>
                          <th className="px-3 py-2 text-left font-semibold">Type</th>
                          <th className="px-3 py-2 text-left font-semibold">Issued Date</th>
                          <th className="px-3 py-2 text-left font-semibold">Validity</th>
                          <th className="px-3 py-2 text-left font-semibold">Verification Code</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {profile.certificates.map((c) => (
                          <tr key={c.id}>
                            <td className="px-3 py-2 font-mono font-medium text-slate-900">{c.number}</td>
                            <td className="px-3 py-2">{c.certificate_type_name}</td>
                            <td className="px-3 py-2 text-slate-500">{c.issued_at || 'N/A'}</td>
                            <td className="px-3 py-2">
                              {c.valid_until ? (c.is_expired ? 'Expired' : c.valid_until) : 'Permanent'}
                            </td>
                            <td className="px-3 py-2 font-mono text-slate-600">{c.verification_code}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-xs text-slate-400 italic">No certificates issued yet.</p>
                )}
              </div>

              {/* Editable Fields Form (Principal has read-only view) */}
              <form onSubmit={handleSubmit} className="space-y-4 pt-2 border-t border-slate-200">
                <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                  Profile Information & Preferences {isPrincipal && '(Read-Only for Principal)'}
                </h4>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Passing-Out Batch</label>
                    <select
                      name="batch"
                      value={formData.batch || ''}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    >
                      {batches.map((b) => (
                        <option key={b.id} value={b.id}>{b.name}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Contact Email</label>
                    <input
                      type="email"
                      name="contact_email"
                      value={formData.contact_email}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Contact Mobile</label>
                    <input
                      type="text"
                      name="contact_mobile"
                      value={formData.contact_mobile}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Current City</label>
                    <input
                      type="text"
                      name="current_city"
                      value={formData.current_city}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Current Country</label>
                    <input
                      type="text"
                      name="current_country"
                      value={formData.current_country}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Current Address</label>
                    <input
                      type="text"
                      name="current_address"
                      value={formData.current_address}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Occupation Title / Role</label>
                    <input
                      type="text"
                      name="occupation_title"
                      value={formData.occupation_title}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      placeholder="e.g. Senior Software Engineer"
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Organisation / Company</label>
                    <input
                      type="text"
                      name="occupation_organisation"
                      value={formData.occupation_organisation}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      placeholder="e.g. Google India"
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Higher-Ed Institution</label>
                    <input
                      type="text"
                      name="higher_education_institution"
                      value={formData.higher_education_institution}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      placeholder="e.g. IIT Bombay"
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Higher-Ed Degree & Field</label>
                    <div className="grid grid-cols-2 gap-2">
                      <input
                        type="text"
                        name="higher_education_degree"
                        value={formData.higher_education_degree}
                        onChange={handleChange}
                        disabled={isPrincipal}
                        placeholder="Degree (e.g. B.Tech)"
                        className="rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                      />
                      <input
                        type="text"
                        name="higher_education_field"
                        value={formData.higher_education_field}
                        onChange={handleChange}
                        disabled={isPrincipal}
                        placeholder="Field (e.g. CS)"
                        className="rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">LinkedIn Profile URL</label>
                    <input
                      type="url"
                      name="linkedin_url"
                      value={formData.linkedin_url}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      placeholder="https://linkedin.com/in/..."
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Personal Website / Portfolio</label>
                    <input
                      type="url"
                      name="personal_website"
                      value={formData.personal_website}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      placeholder="https://..."
                      className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                    />
                  </div>
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 mb-1 text-xs">Bio & Summary</label>
                  <textarea
                    rows={2}
                    name="bio"
                    value={formData.bio}
                    onChange={handleChange}
                    disabled={isPrincipal}
                    className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 mb-1 text-xs">Key Achievements</label>
                  <textarea
                    rows={2}
                    name="achievements"
                    value={formData.achievements}
                    onChange={handleChange}
                    disabled={isPrincipal}
                    className="w-full rounded-xl border-slate-300 text-xs focus:border-indigo-500 focus:ring-indigo-500 disabled:bg-slate-50"
                  />
                </div>

                {/* Flags */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                  <label className="flex items-start gap-2.5 p-3 rounded-xl border border-slate-200 cursor-pointer hover:bg-slate-50 transition">
                    <input
                      type="checkbox"
                      name="hide_from_directory"
                      checked={formData.hide_from_directory}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      className="mt-0.5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                    />
                    <div>
                      <span className="font-semibold text-slate-800 text-xs block">Hide from Directory</span>
                      <span className="text-[11px] text-slate-500">
                        Hides this alumnus from batchmate peer searches in the portal.
                      </span>
                    </div>
                  </label>

                  <label className="flex items-start gap-2.5 p-3 rounded-xl border border-rose-200 bg-rose-50/30 cursor-pointer hover:bg-rose-50/60 transition">
                    <input
                      type="checkbox"
                      name="do_not_contact"
                      checked={formData.do_not_contact}
                      onChange={handleChange}
                      disabled={isPrincipal}
                      className="mt-0.5 rounded border-rose-300 text-rose-600 focus:ring-rose-500"
                    />
                    <div>
                      <span className="font-semibold text-rose-900 text-xs block">Do Not Contact (DNC)</span>
                      <span className="text-[11px] text-rose-600">
                        Admin-only flag for deceased or opt-out alumni. Excludes from outreach.
                      </span>
                    </div>
                  </label>
                </div>

                {!isPrincipal && (
                  <div className="flex justify-end gap-2 pt-4 border-t border-slate-100">
                    <button
                      type="button"
                      onClick={onClose}
                      className="px-4 py-2 border border-slate-300 text-slate-700 font-medium text-xs rounded-xl hover:bg-slate-50 transition"
                    >
                      Close
                    </button>
                    <button
                      type="submit"
                      disabled={isSaving}
                      className="px-5 py-2 bg-indigo-600 text-white font-semibold text-xs rounded-xl hover:bg-indigo-700 shadow-xs transition disabled:opacity-50"
                    >
                      {isSaving ? 'Saving...' : 'Save Profile Changes'}
                    </button>
                  </div>
                )}
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
