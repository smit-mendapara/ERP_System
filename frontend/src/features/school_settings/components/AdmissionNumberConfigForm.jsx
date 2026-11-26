import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { schoolSettingsApi } from '../api/schoolSettingsApi'

import AppSelect from '@/components/ui/AppSelect'
export function AdmissionNumberConfigForm() {
  const queryClient = useQueryClient()
  const [prefix, setPrefix] = useState('STU')
  const [sequenceLength, setSequenceLength] = useState(4)
  const [errorMsg, setErrorMsg] = useState('')
  const [successMsg, setSuccessMsg] = useState('')

  const { data: config, isLoading, isError } = useQuery({
    queryKey: ['admission-number-config'],
    queryFn: schoolSettingsApi.getAdmissionNumberConfig,
  })

  useEffect(() => {
    if (config) {
      setPrefix(config.prefix || 'STU')
      setSequenceLength(config.sequence_length || 4)
    }
  }, [config])

  const mutation = useMutation({
    mutationFn: (updated) => schoolSettingsApi.updateAdmissionNumberConfig(updated),
    onSuccess: (data) => {
      queryClient.setQueryData(['admission-number-config'], data)
      setSuccessMsg('Admission Number Configuration saved successfully.')
      setErrorMsg('')
      setTimeout(() => setSuccessMsg(''), 4000)
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp) {
        const first = Object.values(resp)[0]
        setErrorMsg(Array.isArray(first) ? first[0] : String(first))
      } else {
        setErrorMsg('Failed to update configuration.')
      }
      setSuccessMsg('')
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setErrorMsg('')
    setSuccessMsg('')
    mutation.mutate({
      prefix: prefix.trim().toUpperCase(),
      sequence_length: Number(sequenceLength),
    })
  }

  // Calculate live preview
  const sampleSeq = '1'.padStart(Number(sequenceLength) || 4, '0')
  const livePreview = `${prefix.trim().toUpperCase() || 'STU'}2026${sampleSeq}`

  if (isLoading) {
    return <div className="p-8 text-center text-muted-foreground">Loading configuration...</div>
  }

  if (isError) {
    return <div className="p-8 text-center text-rose-500">Error loading admission number configuration.</div>
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h2 className="text-lg font-semibold text-foreground">Admission Number Configuration</h2>
        <p className="text-sm text-muted-foreground mt-1">
          Configure the automated sequential admission number format assigned to newly admitted students.
          Format: <span className="font-mono font-medium text-foreground">{`{PREFIX}{YEAR}{SEQUENCE}`}</span>.
        </p>
      </div>

      {successMsg && (
        <div className="p-3 bg-primary/10 border border-primary/30 text-primary rounded-lg text-sm">
          {successMsg}
        </div>
      )}

      {errorMsg && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg text-sm">
          {errorMsg}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-5">
        <div>
          <label className="block text-sm font-medium text-foreground mb-1">
            Admission Number Prefix <span className="text-rose-500">*</span>
          </label>
          <input
            type="text"
            value={prefix}
            onChange={(e) => setPrefix(e.target.value.toUpperCase())}
            maxLength={16}
            required
            className="w-full px-3 py-2 border border-border rounded-lg font-mono text-sm focus:ring-2 focus:ring-ring focus:outline-none"
            placeholder="e.g. STU or DPS"
          />
          <p className="text-xs text-muted-foreground mt-1">Letters and digits only (uppercase).</p>
        </div>

        <div>
          <label className="block text-sm font-medium text-foreground mb-1">
            Sequence Digits (Zero Padding) <span className="text-rose-500">*</span>
          </label>
          <AppSelect
            value={sequenceLength}
            onChange={(e) => setSequenceLength(Number(e.target.value))}
            className="w-full px-3 py-2 border border-border rounded-lg text-sm focus:ring-2 focus:ring-ring focus:outline-none"
          >
            <option value={3}>3 digits (e.g. 001)</option>
            <option value={4}>4 digits (e.g. 0001) - Recommended</option>
            <option value={5}>5 digits (e.g. 00001)</option>
            <option value={6}>6 digits (e.g. 000001)</option>
          </AppSelect>
          <p className="text-xs text-muted-foreground mt-1">
            Each academic session starts independently at sequence 1.
          </p>
        </div>

        {/* Live Preview Card */}
        <div className="bg-muted/50 border border-border rounded-xl p-4">
          <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-1">
            Sample Generated Admission Number
          </div>
          <div className="text-2xl font-mono font-bold text-primary">
            {livePreview}
          </div>
          <p className="text-xs text-muted-foreground mt-2">
            The year component is dynamically retrieved from the selected Academic Year's starting calendar year.
          </p>
        </div>

        <button
          type="submit"
          disabled={mutation.isPending}
          className="px-5 py-2.5 bg-primary hover:bg-primary/90 text-white rounded-lg text-sm font-medium transition cursor-pointer disabled:opacity-50"
        >
          {mutation.isPending ? 'Saving...' : 'Save Configuration'}
        </button>
      </form>
    </div>
  )
}

export default AdmissionNumberConfigForm
