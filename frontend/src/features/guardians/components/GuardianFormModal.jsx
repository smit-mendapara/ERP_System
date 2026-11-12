import { useState, useEffect } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import Modal from '../../../components/ui/Modal'
import Button from '../../../components/ui/Button'
import Input from '../../../components/ui/Input'
import Alert from '../../../components/ui/Alert'
import guardiansApi from '../api/guardiansApi'

export function GuardianFormModal({ isOpen, onClose, guardian = null, onSuccess }) {
  const queryClient = useQueryClient()
  const isEdit = Boolean(guardian?.id)

  const [fullName, setFullName] = useState('')
  const [mobileNumber, setMobileNumber] = useState('')
  const [email, setEmail] = useState('')
  const [occupation, setOccupation] = useState('')
  const [address, setAddress] = useState('')
  const [isActive, setIsActive] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (guardian) {
      setFullName(guardian.full_name || '')
      setMobileNumber(guardian.mobile_number || '')
      setEmail(guardian.email || '')
      setOccupation(guardian.occupation || '')
      setAddress(guardian.address || '')
      setIsActive(guardian.is_active ?? true)
    } else {
      setFullName('')
      setMobileNumber('')
      setEmail('')
      setOccupation('')
      setAddress('')
      setIsActive(true)
    }
    setError(null)
  }, [guardian, isOpen])

  const mutation = useMutation({
    mutationFn: (payload) => {
      if (isEdit) {
        return guardiansApi.updateGuardian(guardian.id, payload)
      }
      return guardiansApi.createGuardian(payload)
    },
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ['guardians'] })
      if (guardian?.id) {
        queryClient.invalidateQueries({ queryKey: ['guardian', guardian.id] })
      }
      if (onSuccess) onSuccess(saved)
      onClose()
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp && typeof resp === 'object') {
        const first = Object.values(resp)[0]
        setError(Array.isArray(first) ? first[0] : String(first))
      } else {
        setError('Failed to save guardian profile.')
      }
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setError(null)

    if (!fullName.trim()) {
      setError('Full name is required.')
      return
    }
    if (!mobileNumber.trim()) {
      setError('Mobile number is required.')
      return
    }

    mutation.mutate({
      full_name: fullName.trim(),
      mobile_number: mobileNumber.trim(),
      email: email.trim(),
      occupation: occupation.trim(),
      address: address.trim(),
      is_active: isActive,
    })
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? 'Edit Guardian Profile' : 'Register New Guardian'}
      maxWidth="max-w-lg"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <Alert variant="danger" onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        <Input
          label="Full Name *"
          placeholder="e.g. Ramesh Chandra Sharma"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          required
        />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Input
            label="Mobile Number *"
            placeholder="e.g. +91 9876543210"
            value={mobileNumber}
            onChange={(e) => setMobileNumber(e.target.value)}
            required
          />

          <Input
            label="Email Address"
            type="email"
            placeholder="e.g. ramesh@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>

        <Input
          label="Occupation"
          placeholder="e.g. Mechanical Engineer / Business"
          value={occupation}
          onChange={(e) => setOccupation(e.target.value)}
        />

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Residential Address
          </label>
          <textarea
            rows={3}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            placeholder="Street address, house/flat number, city, postal code..."
            value={address}
            onChange={(e) => setAddress(e.target.value)}
          />
        </div>

        <div className="flex items-center gap-2 pt-1">
          <input
            type="checkbox"
            id="guardian_is_active"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 cursor-pointer"
          />
          <label htmlFor="guardian_is_active" className="text-sm font-medium text-slate-700 cursor-pointer">
            Active Guardian Profile
          </label>
        </div>

        <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" disabled={mutation.isPending}>
            {mutation.isPending ? 'Saving...' : isEdit ? 'Save Changes' : 'Create Guardian'}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

export default GuardianFormModal

