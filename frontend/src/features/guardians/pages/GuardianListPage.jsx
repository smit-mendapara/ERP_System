import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import guardiansApi from '../api/guardiansApi'
import Alert from '../../../components/ui/Alert'
import Modal from '../../../components/ui/Modal'

export function GuardianListPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL') // 'ALL' | 'ACTIVE' | 'INACTIVE'
  const [feedback, setFeedback] = useState(null)
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false)

  // New Family Form State
  const [familyLabel, setFamilyLabel] = useState('')
  const [primaryName, setPrimaryName] = useState('')
  const [primaryMobile, setPrimaryMobile] = useState('')
  const [primaryEmail, setPrimaryEmail] = useState('')
  const [primaryOccupation, setPrimaryOccupation] = useState('')
  const [primaryAddress, setPrimaryAddress] = useState('')
  const [formError, setFormError] = useState(null)

  // Fetch families directory
  const { data: families = [], isLoading, isError, error } = useQuery({
    queryKey: ['families', search, statusFilter],
    queryFn: () => {
      const params = {}
      if (search.trim()) params.search = search.trim()
      if (statusFilter === 'ACTIVE') params.is_active = true
      if (statusFilter === 'INACTIVE') params.is_active = false
      return guardiansApi.getFamilies(params)
    },
  })

  // Toggle Family Status
  const toggleStatusMutation = useMutation({
    mutationFn: (id) => guardiansApi.toggleFamilyStatus(id),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ['families'] })
      setFeedback({
        type: 'success',
        message: `Family '${updated.display_name}' status changed to ${updated.is_active ? 'Active' : 'Inactive'}.`,
      })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      setFeedback({
        type: 'danger',
        message: err.response?.data?.detail || 'Failed to update family status.',
      })
    },
  })

  // Create Family Mutation
  const createFamilyMutation = useMutation({
    mutationFn: (payload) => guardiansApi.createFamily(payload),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ['families'] })
      setIsCreateModalOpen(false)
      resetForm()
      setFeedback({
        type: 'success',
        message: `Family '${created.display_name}' created successfully.`,
      })
      setTimeout(() => setFeedback(null), 4000)
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp && typeof resp === 'object') {
        const first = Object.values(resp)[0]
        setFormError(Array.isArray(first) ? first[0] : String(first))
      } else {
        setFormError('Failed to create family.')
      }
    },
  })

  const resetForm = () => {
    setFamilyLabel('')
    setPrimaryName('')
    setPrimaryMobile('')
    setPrimaryEmail('')
    setPrimaryOccupation('')
    setPrimaryAddress('')
    setFormError(null)
  }

  const handleCreateSubmit = (e) => {
    e.preventDefault()
    setFormError(null)

    if (!primaryName.trim()) {
      setFormError('Primary guardian name is required.')
      return
    }
    if (!primaryMobile.trim()) {
      setFormError('Primary guardian mobile number is required.')
      return
    }

    createFamilyMutation.mutate({
      family_label: familyLabel.trim() || undefined,
      guardians: [
        {
          full_name: primaryName.trim(),
          mobile_number: primaryMobile.trim(),
          email: primaryEmail.trim() || undefined,
          occupation: primaryOccupation.trim() || undefined,
          address: primaryAddress.trim() || undefined,
          is_primary: true,
        },
      ],
    })
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Guardian & Family Management</h1>
          <p className="text-sm text-slate-500 mt-1">
            Family directory organizing guardians, enrolled children, and student-guardian relationships.
          </p>
        </div>

        <button
          onClick={() => {
            resetForm()
            setIsCreateModalOpen(true)
          }}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-xs transition cursor-pointer self-start sm:self-auto"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          <span>Register Family</span>
        </button>
      </div>

      {feedback && (
        <Alert variant={feedback.type} onClose={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {/* Filter Bar */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs flex flex-col md:flex-row gap-4 items-stretch md:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <input
            type="text"
            className="w-full pl-9 pr-4 py-2 border border-slate-300 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            placeholder="Search by primary guardian, guardian name, mobile, or label..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <svg
            className="w-4 h-4 text-slate-400 absolute left-3 top-3"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>

        <div className="flex items-center gap-1.5 self-start md:self-auto">
          {[
            { id: 'ALL', label: 'All Families' },
            { id: 'ACTIVE', label: 'Active Only' },
            { id: 'INACTIVE', label: 'Inactive' },
          ].map((pill) => (
            <button
              key={pill.id}
              onClick={() => setStatusFilter(pill.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer transition ${
                statusFilter === pill.id
                  ? 'bg-indigo-600 text-white shadow-xs'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {pill.label}
            </button>
          ))}
        </div>
      </div>

      {/* Family Directory Table */}
      {isLoading ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-500 text-sm">
          Loading family directory...
        </div>
      ) : isError ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-rose-500 text-sm">
          Failed to load families directory. {error?.response?.data?.detail || ''}
        </div>
      ) : families.length === 0 ? (
        <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-12 text-center">
          <svg className="w-12 h-12 mx-auto text-slate-300 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
          </svg>
          <h3 className="text-base font-semibold text-slate-800">No Family Records Found</h3>
          <p className="text-sm text-slate-500 mt-1 max-w-sm mx-auto">
            {search ? 'Try clearing or modifying your search query.' : 'Get started by registering a family or admitting a student.'}
          </p>
          {!search && (
            <button
              onClick={() => setIsCreateModalOpen(true)}
              className="mt-4 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold transition cursor-pointer"
            >
              + Register First Family
            </button>
          )}
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50/80 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  <th className="py-3.5 px-6">Family & Primary Guardian</th>
                  <th className="py-3.5 px-6">Primary Contact</th>
                  <th className="py-3.5 px-6">Other Guardians</th>
                  <th className="py-3.5 px-6 text-center">Children Enrolled</th>
                  <th className="py-3.5 px-6">Status</th>
                  <th className="py-3.5 px-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {families.map((fam) => (
                  <tr key={fam.id} className="hover:bg-slate-50/60 transition">
                    <td className="py-4 px-6">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-700 flex items-center justify-center font-bold text-sm shrink-0 border border-indigo-100">
                          {fam.display_name?.charAt(0).toUpperCase() || 'F'}
                        </div>
                        <div>
                          <Link
                            to={`/guardians/${fam.id}`}
                            className="font-bold text-slate-900 hover:text-indigo-600 transition"
                          >
                            {fam.display_name}
                          </Link>
                          {fam.family_label && (
                            <p className="text-xs text-slate-500 mt-0.5">
                              Label: {fam.family_label}
                            </p>
                          )}
                        </div>
                      </div>
                    </td>

                    <td className="py-4 px-6 text-xs text-slate-600">
                      <div className="font-semibold text-slate-800">{fam.primary_guardian_mobile || '—'}</div>
                      {fam.primary_guardian_email && (
                        <div className="text-slate-500 mt-0.5">{fam.primary_guardian_email}</div>
                      )}
                    </td>

                    <td className="py-4 px-6 text-xs text-slate-700">
                      {fam.other_guardian_names && fam.other_guardian_names.length > 0 ? (
                        <div className="flex flex-wrap gap-1">
                          {fam.other_guardian_names.map((name, i) => (
                            <span
                              key={i}
                              className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 text-xs"
                            >
                              {name}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="text-slate-400">None</span>
                      )}
                    </td>

                    <td className="py-4 px-6 text-center">
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
                        {fam.children_count || 0} {fam.children_count === 1 ? 'Child' : 'Children'}
                      </span>
                    </td>

                    <td className="py-4 px-6">
                      {fam.is_active ? (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                          Active
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-500">
                          Inactive
                        </span>
                      )}
                    </td>

                    <td className="py-4 px-6 text-right">
                      <div className="flex items-center justify-end gap-2 text-xs font-medium">
                        <Link
                          to={`/guardians/${fam.id}`}
                          className="px-2.5 py-1 text-indigo-600 hover:bg-indigo-50 rounded-lg transition"
                        >
                          View Dossier
                        </Link>
                        <button
                          onClick={() => toggleStatusMutation.mutate(fam.id)}
                          disabled={toggleStatusMutation.isPending}
                          className={`px-2.5 py-1 rounded-lg transition cursor-pointer ${
                            fam.is_active
                              ? 'text-rose-600 hover:bg-rose-50'
                              : 'text-emerald-600 hover:bg-emerald-50'
                          }`}
                        >
                          {fam.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Register New Family Modal */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Register New Family Unit"
        maxWidth="max-w-lg"
      >
        <form onSubmit={handleCreateSubmit} className="space-y-4">
          {formError && (
            <Alert variant="danger" onClose={() => setFormError(null)}>
              {formError}
            </Alert>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Family Label (Optional)
            </label>
            <input
              type="text"
              className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
              placeholder="e.g. Agrawal Household, Mehta Family"
              value={familyLabel}
              onChange={(e) => setFamilyLabel(e.target.value)}
            />
            <p className="text-[11px] text-slate-400 mt-1">
              Internal reference label. Main directory title is the Primary Guardian's full name.
            </p>
          </div>

          <div className="pt-2 border-t border-slate-100">
            <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider mb-2">
              Primary Guardian Profile
            </h4>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Full Name <span className="text-rose-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
                  placeholder="e.g. Rajesh Kumar Sharma"
                  value={primaryName}
                  onChange={(e) => setPrimaryName(e.target.value)}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Mobile Number <span className="text-rose-500">*</span>
                  </label>
                  <input
                    type="tel"
                    required
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
                    placeholder="10-digit number"
                    value={primaryMobile}
                    onChange={(e) => setPrimaryMobile(e.target.value)}
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Email
                  </label>
                  <input
                    type="email"
                    className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
                    placeholder="name@example.com"
                    value={primaryEmail}
                    onChange={(e) => setPrimaryEmail(e.target.value)}
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Occupation
                </label>
                <input
                  type="text"
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
                  placeholder="e.g. Software Engineer, Business Owner"
                  value={primaryOccupation}
                  onChange={(e) => setPrimaryOccupation(e.target.value)}
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Residential Address
                </label>
                <textarea
                  rows={2}
                  className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
                  placeholder="Street, City, Pin Code"
                  value={primaryAddress}
                  onChange={(e) => setPrimaryAddress(e.target.value)}
                />
              </div>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <button
              type="button"
              onClick={() => setIsCreateModalOpen(false)}
              className="px-4 py-2 border border-slate-300 rounded-xl text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createFamilyMutation.isPending}
              className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold shadow-xs cursor-pointer"
            >
              {createFamilyMutation.isPending ? 'Registering...' : 'Register Family'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

export default GuardianListPage
