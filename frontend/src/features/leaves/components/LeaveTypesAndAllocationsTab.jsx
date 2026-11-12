import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import leavesApi from '../api/leavesApi'
import Button from '../../../components/ui/Button'
import Badge from '../../../components/ui/Badge'
import Alert from '../../../components/ui/Alert'
import Modal from '../../../components/ui/Modal'

export default function LeaveTypesAndAllocationsTab({
  leaveTypes = [],
  academicYears = [],
  selectedYearId = '',
  onSelectYear = () => {},
}) {
  const queryClient = useQueryClient()

  // Modals
  const [typeModalOpen, setTypeModalOpen] = useState(false)
  const [editingType, setEditingType] = useState(null)
  const [typeFormData, setTypeFormData] = useState({
    name: '',
    code: '',
    description: '',
    is_paid: true,
    annual_quota: '12.0',
    is_carry_forward_enabled: false,
    max_carry_forward_days: '0.0',
    is_half_day_allowed: true,
    is_document_required: false,
    is_active: true,
  })

  const [feedback, setFeedback] = useState({ type: '', text: '' })

  // Allocations query
  const { data: allocations = [], isLoading: isAllocLoading } = useQuery({
    queryKey: ['staff-allocations', selectedYearId],
    queryFn: () => leavesApi.getAllocations({ academic_year: selectedYearId }),
    enabled: Boolean(selectedYearId),
  })

  // Toggle active mutation
  const toggleMutation = useMutation({
    mutationFn: (id) => leavesApi.toggleLeaveTypeActive(id),
    onSuccess: (updated) => {
      queryClient.invalidateQueries(['leave-types'])
      setFeedback({
        type: 'success',
        text: `Leave type "${updated.name}" is now ${updated.is_active ? 'Active' : 'Inactive'}.`,
      })
      setTimeout(() => setFeedback({ type: '', text: '' }), 4000)
    },
    onError: (err) => {
      const data = err.response?.data
      setFeedback({ type: 'danger', text: typeof data === 'object' ? Object.values(data).flat().join(' ') : err.message })
    },
  })

  // Save Leave Type mutation
  const saveTypeMutation = useMutation({
    mutationFn: (data) => {
      if (editingType?.id) {
        return leavesApi.updateLeaveType(editingType.id, data)
      }
      return leavesApi.createLeaveType(data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['leave-types'])
      setTypeModalOpen(false)
      setFeedback({ type: 'success', text: 'Leave classification saved successfully.' })
      setTimeout(() => setFeedback({ type: '', text: '' }), 4000)
    },
    onError: (err) => {
      const data = err.response?.data
      setFeedback({ type: 'danger', text: typeof data === 'object' ? Object.values(data).flat().join(' ') : err.message })
    },
  })

  const handleOpenCreateType = () => {
    setEditingType(null)
    setTypeFormData({
      name: '',
      code: '',
      description: '',
      is_paid: true,
      annual_quota: '12.0',
      is_carry_forward_enabled: false,
      max_carry_forward_days: '0.0',
      is_half_day_allowed: true,
      is_document_required: false,
      is_active: true,
    })
    setTypeModalOpen(true)
  }

  const handleOpenEditType = (lt) => {
    setEditingType(lt)
    setTypeFormData({
      name: lt.name,
      code: lt.code,
      description: lt.description || '',
      is_paid: lt.is_paid,
      annual_quota: String(lt.annual_quota),
      is_carry_forward_enabled: lt.is_carry_forward_enabled,
      max_carry_forward_days: String(lt.max_carry_forward_days),
      is_half_day_allowed: lt.is_half_day_allowed,
      is_document_required: lt.is_document_required,
      is_active: lt.is_active,
    })
    setTypeModalOpen(true)
  }

  const handleSaveTypeSubmit = (e) => {
    e.preventDefault()
    saveTypeMutation.mutate(typeFormData)
  }

  return (
    <div className="space-y-8">
      {feedback.text && (
        <Alert variant={feedback.type} onClose={() => setFeedback({ type: '', text: '' })}>
          {feedback.text}
        </Alert>
      )}

      {/* 1. Leave Classifications Section */}
      <div className="space-y-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-slate-800">Leave Classifications & Policies</h3>
            <p className="text-xs text-slate-500">
              Configure statutory, paid, unpaid, carry-forward, and half-day rules for leave types.
            </p>
          </div>

          <Button variant="primary" onClick={handleOpenCreateType} className="text-xs shrink-0">
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            Add Leave Classification
          </Button>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold text-slate-600 uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="p-4">Name / Code</th>
                  <th className="p-4">Compensation</th>
                  <th className="p-4 text-center">Annual Quota</th>
                  <th className="p-4 text-center">Carry Forward</th>
                  <th className="p-4 text-center">Half-Day</th>
                  <th className="p-4 text-center">Doc Req</th>
                  <th className="p-4 text-center">Status</th>
                  <th className="p-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {leaveTypes.map((lt) => (
                  <tr key={lt.id} className="hover:bg-slate-50/80 transition">
                    <td className="p-4">
                      <div className="font-semibold text-slate-900">{lt.name}</div>
                      <div className="font-mono text-xs text-slate-400">{lt.code}</div>
                    </td>

                    <td className="p-4">
                      <Badge variant={lt.is_paid ? 'primary' : 'default'}>
                        {lt.is_paid ? 'Paid' : 'Unpaid (Loss of Pay)'}
                      </Badge>
                    </td>

                    <td className="p-4 text-center font-bold text-slate-800 text-xs">
                      {lt.is_paid ? `${lt.annual_quota} days` : '—'}
                    </td>

                    <td className="p-4 text-center text-xs">
                      {lt.is_carry_forward_enabled ? (
                        <span className="text-emerald-700 font-medium">
                          Up to {lt.max_carry_forward_days}d
                        </span>
                      ) : (
                        <span className="text-slate-400">Disabled</span>
                      )}
                    </td>

                    <td className="p-4 text-center text-xs">
                      {lt.is_half_day_allowed ? (
                        <span className="text-emerald-600 font-semibold">Allowed</span>
                      ) : (
                        <span className="text-slate-400">Full day only</span>
                      )}
                    </td>

                    <td className="p-4 text-center text-xs">
                      {lt.is_document_required ? (
                        <span className="text-amber-700 font-semibold">Required</span>
                      ) : (
                        <span className="text-slate-400">Optional</span>
                      )}
                    </td>

                    <td className="p-4 text-center">
                      <Badge variant={lt.is_active ? 'success' : 'default'}>
                        {lt.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </td>

                    <td className="p-4 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => handleOpenEditType(lt)}
                          className="text-xs"
                        >
                          Edit
                        </Button>
                        <Button
                          variant="secondary"
                          size="sm"
                          disabled={toggleMutation.isPending}
                          onClick={() => toggleMutation.mutate(lt.id)}
                          className={`text-xs ${
                            lt.is_active ? 'text-amber-700 hover:bg-amber-50' : 'text-emerald-700 hover:bg-emerald-50'
                          }`}
                        >
                          {lt.is_active ? 'Deactivate' : 'Activate'}
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* 2. Staff Annual Quotas & Allocations */}
      <div className="space-y-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-slate-800">Staff Annual Quota Ledger</h3>
            <p className="text-xs text-slate-500">
              Review staff allocations and carry-forward balances for policy academic years.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Year:</span>
            <select
              value={selectedYearId}
              onChange={(e) => onSelectYear(e.target.value)}
              className="text-xs rounded-lg border border-slate-300 p-2 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500"
            >
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
          {isAllocLoading ? (
            <div className="py-12 text-center text-slate-500 text-sm">Loading staff allocations...</div>
          ) : allocations.length === 0 ? (
            <div className="py-12 text-center text-slate-500 text-xs">
              No custom allocations configured for this year. Staff default to the standard annual quotas
              defined under Leave Classifications.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold text-slate-600 uppercase tracking-wider border-b border-slate-200">
                  <tr>
                    <th className="p-4">Staff Member</th>
                    <th className="p-4">Leave Type</th>
                    <th className="p-4 text-center">Allocated</th>
                    <th className="p-4 text-center">Carried Forward</th>
                    <th className="p-4 text-center">Total Credited</th>
                    <th className="p-4">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {allocations.map((a) => (
                    <tr key={a.id} className="hover:bg-slate-50/80 transition">
                      <td className="p-4">
                        <div className="font-semibold text-slate-900">{a.staff_name}</div>
                        <div className="text-xs text-slate-400">{a.staff_employee_id}</div>
                      </td>
                      <td className="p-4 text-xs font-medium text-slate-800">{a.leave_type_name}</td>
                      <td className="p-4 text-center text-xs font-semibold text-slate-700">
                        {a.allocated_days} days
                      </td>
                      <td className="p-4 text-center text-xs text-slate-600">
                        {a.carried_forward_days} days
                      </td>
                      <td className="p-4 text-center text-xs font-bold text-indigo-700">
                        {a.total_credited_days} days
                      </td>
                      <td className="p-4 text-xs text-slate-500 max-w-xs truncate">{a.notes || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Modal: Create / Edit Leave Classification */}
      {typeModalOpen && (
        <Modal
          isOpen={typeModalOpen}
          onClose={() => setTypeModalOpen(false)}
          title={editingType ? 'Edit Leave Classification' : 'Add Leave Classification'}
          maxWidth="max-w-lg"
        >
          <form onSubmit={handleSaveTypeSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                Leave Classification Name *
              </label>
              <input
                type="text"
                required
                value={typeFormData.name}
                onChange={(e) => {
                  const name = e.target.value
                  setTypeFormData((prev) => ({
                    ...prev,
                    name,
                    code: editingType ? prev.code : name.toUpperCase().replace(/[^A-Z0-9]+/g, '_'),
                  }))
                }}
                placeholder="e.g. Study Leave, Sabbatical"
                className="w-full text-sm rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                Unique Code *
              </label>
              <input
                type="text"
                required
                value={typeFormData.code}
                onChange={(e) => setTypeFormData((prev) => ({ ...prev, code: e.target.value.toUpperCase() }))}
                placeholder="e.g. STUDY"
                className="w-full text-sm uppercase font-mono rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                  Default Annual Quota (Days) *
                </label>
                <input
                  type="number"
                  step="0.5"
                  min="0"
                  required
                  value={typeFormData.annual_quota}
                  onChange={(e) => setTypeFormData((prev) => ({ ...prev, annual_quota: e.target.value }))}
                  className="w-full text-sm rounded-lg border border-slate-300 p-2.5 focus:ring-2 focus:ring-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                  Compensation Type
                </label>
                <select
                  value={typeFormData.is_paid ? 'true' : 'false'}
                  onChange={(e) => setTypeFormData((prev) => ({ ...prev, is_paid: e.target.value === 'true' }))}
                  className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="true">Paid Leave</option>
                  <option value="false">Unpaid (Loss of Pay)</option>
                </select>
              </div>
            </div>

            {/* Carry forward options */}
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg space-y-2">
              <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-800">
                <input
                  type="checkbox"
                  checked={typeFormData.is_carry_forward_enabled}
                  onChange={(e) => setTypeFormData((prev) => ({ ...prev, is_carry_forward_enabled: e.target.checked }))}
                  className="w-4 h-4 rounded text-indigo-600 focus:ring-indigo-500"
                />
                <span>Allow Unspent Balance to Carry Forward</span>
              </label>

              {typeFormData.is_carry_forward_enabled && (
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 uppercase tracking-wider mb-1">
                    Max Carry-Forward Days
                  </label>
                  <input
                    type="number"
                    step="0.5"
                    min="0"
                    value={typeFormData.max_carry_forward_days}
                    onChange={(e) => setTypeFormData((prev) => ({ ...prev, max_carry_forward_days: e.target.value }))}
                    className="w-full text-xs rounded-lg border border-slate-300 p-2 bg-white"
                  />
                </div>
              )}
            </div>

            {/* Checkboxes: Half-day, Document required */}
            <div className="grid grid-cols-2 gap-3 pt-1">
              <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={typeFormData.is_half_day_allowed}
                  onChange={(e) => setTypeFormData((prev) => ({ ...prev, is_half_day_allowed: e.target.checked }))}
                  className="w-4 h-4 rounded text-indigo-600 focus:ring-indigo-500"
                />
                <span>Allow Half-Day</span>
              </label>

              <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={typeFormData.is_document_required}
                  onChange={(e) => setTypeFormData((prev) => ({ ...prev, is_document_required: e.target.checked }))}
                  className="w-4 h-4 rounded text-indigo-600 focus:ring-indigo-500"
                />
                <span>Document Required</span>
              </label>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-200">
              <Button variant="secondary" type="button" onClick={() => setTypeModalOpen(false)}>
                Cancel
              </Button>
              <Button variant="primary" type="submit" disabled={saveTypeMutation.isPending}>
                {saveTypeMutation.isPending ? 'Saving...' : editingType ? 'Update Policy' : 'Create Classification'}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}

