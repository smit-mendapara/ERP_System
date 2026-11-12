import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { schoolSettingsApi } from '../api/schoolSettingsApi'

export function RollNumberConfigForm() {
  const queryClient = useQueryClient()
  const [sortBy, setSortBy] = useState('FIRST_NAME')
  const [errorMsg, setErrorMsg] = useState('')
  const [successMsg, setSuccessMsg] = useState('')

  const { data: config, isLoading, isError } = useQuery({
    queryKey: ['roll-number-config'],
    queryFn: schoolSettingsApi.getRollNumberConfig,
  })

  useEffect(() => {
    if (config) {
      setSortBy(config.sort_by || 'FIRST_NAME')
    }
  }, [config])

  const mutation = useMutation({
    mutationFn: (updated) => schoolSettingsApi.updateRollNumberConfig(updated),
    onSuccess: (data) => {
      queryClient.setQueryData(['roll-number-config'], data)
      setSuccessMsg('Roll Number Configuration updated successfully.')
      setErrorMsg('')
      setTimeout(() => setSuccessMsg(''), 4000)
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp) {
        const first = Object.values(resp)[0]
        setErrorMsg(Array.isArray(first) ? first[0] : String(first))
      } else {
        setErrorMsg('Failed to update roll number configuration.')
      }
      setSuccessMsg('')
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setErrorMsg('')
    setSuccessMsg('')
    mutation.mutate({ sort_by: sortBy })
  }

  if (isLoading) {
    return <div className="p-8 text-center text-slate-500">Loading roll number configuration...</div>
  }

  if (isError) {
    return <div className="p-8 text-center text-rose-500">Error loading configuration.</div>
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Roll Number Configuration</h2>
        <p className="text-sm text-slate-500 mt-1">
          Configure the default sorting preference used during bulk sequential roll-number assignment for academic classes and sections.
        </p>
      </div>

      {successMsg && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-sm">
          {successMsg}
        </div>
      )}

      {errorMsg && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg text-sm">
          {errorMsg}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-2">
            Sort Unassigned Students By:
          </label>
          <div className="space-y-3">
            <label className="flex items-start p-3.5 border rounded-xl cursor-pointer transition hover:bg-slate-50 border-slate-200 has-checked:border-indigo-600 has-checked:bg-indigo-50/40">
              <input
                type="radio"
                name="sortBy"
                value="FIRST_NAME"
                checked={sortBy === 'FIRST_NAME'}
                onChange={(e) => setSortBy(e.target.value)}
                className="mt-0.5 text-indigo-600 focus:ring-indigo-500"
              />
              <div className="ml-3">
                <span className="block text-sm font-medium text-slate-900">
                  First Name (A–Z) <span className="text-xs text-indigo-600 font-semibold">(Default)</span>
                </span>
                <span className="block text-xs text-slate-500 mt-0.5">
                  Orders unassigned students alphabetically by given name (e.g., Aarav Patel $\rightarrow$ Bhavesh Shah).
                </span>
              </div>
            </label>

            <label className="flex items-start p-3.5 border rounded-xl cursor-pointer transition hover:bg-slate-50 border-slate-200 has-checked:border-indigo-600 has-checked:bg-indigo-50/40">
              <input
                type="radio"
                name="sortBy"
                value="LAST_NAME"
                checked={sortBy === 'LAST_NAME'}
                onChange={(e) => setSortBy(e.target.value)}
                className="mt-0.5 text-indigo-600 focus:ring-indigo-500"
              />
              <div className="ml-3">
                <span className="block text-sm font-medium text-slate-900">
                  Last Name (A–Z)
                </span>
                <span className="block text-xs text-slate-500 mt-0.5">
                  Orders unassigned students alphabetically by surname/family name (e.g., Dave Chirag $\rightarrow$ Patel Aarav).
                </span>
              </div>
            </label>
          </div>
        </div>

        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-xs text-amber-900 space-y-1">
          <div className="font-semibold flex items-center gap-1.5">
            <span>Notice on Roll Number Immutability:</span>
          </div>
          <p>
            Bulk roll number assignment calculates new numbers starting after the highest existing roll number in the section.
            Existing assigned student roll numbers are strictly preserved and will never be overwritten or recalculated.
          </p>
        </div>

        <button
          type="submit"
          disabled={mutation.isPending}
          className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-medium transition cursor-pointer disabled:opacity-50"
        >
          {mutation.isPending ? 'Saving...' : 'Save Configuration'}
        </button>
      </form>
    </div>
  )
}

export default RollNumberConfigForm
