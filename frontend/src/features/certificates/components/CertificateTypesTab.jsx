import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import Badge from '../../../components/ui/Badge'

export default function CertificateTypesTab() {
  const queryClient = useQueryClient()
  const [editingType, setEditingType] = useState(null)
  const [formData, setFormData] = useState({})
  const [feedback, setFeedback] = useState({ error: '', success: '' })

  const { data: types = [], isLoading } = useQuery({
    queryKey: ['certificate-types'],
    queryFn: () => certificatesApi.getCertificateTypes(),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }) => certificatesApi.updateCertificateType(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries(['certificate-types'])
      setEditingType(null)
      setFeedback({ error: '', success: 'Certificate type configuration updated successfully.' })
      setTimeout(() => setFeedback({ error: '', success: '' }), 3500)
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || 'Failed to update certificate type.', success: '' })
    },
  })

  const handleEdit = (type) => {
    setEditingType(type)
    setFormData({
      display_name: type.display_name,
      validity_days: type.validity_days || '',
      max_per_student_lifetime: type.max_per_student_lifetime,
      allow_reissue_after_expiry: type.allow_reissue_after_expiry,
      allow_bulk_issue: type.allow_bulk_issue,
      sequence_prefix: type.sequence_prefix,
      sequence_padding: type.sequence_padding,
      is_active: type.is_active,
    })
  }

  const handleSave = (e) => {
    e.preventDefault()
    updateMutation.mutate({
      id: editingType.id,
      data: {
        ...formData,
        validity_days: formData.validity_days ? parseInt(formData.validity_days, 10) : null,
        sequence_padding: parseInt(formData.sequence_padding, 10) || 4,
      },
    })
  }

  if (isLoading) {
    return <div className="py-12 text-center text-slate-500">Loading certificate types...</div>
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-bold text-slate-900">Certificate Types Configuration</h3>
          <p className="text-sm text-slate-500">
            Define system parameters, validity periods, numbering sequences, and lifecycle constraints.
          </p>
        </div>
      </div>

      {feedback.success && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm rounded-xl">
          {feedback.success}
        </div>
      )}
      {feedback.error && (
        <div className="p-4 bg-rose-50 border border-rose-200 text-rose-800 text-sm rounded-xl">
          {feedback.error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {types.map((type) => (
          <div
            key={type.id}
            className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs flex flex-col justify-between hover:border-slate-300 transition"
          >
            <div>
              <div className="flex items-start justify-between mb-3">
                <div>
                  <span className="text-xs font-mono font-bold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-md">
                    {type.code}
                  </span>
                  <h4 className="text-base font-bold text-slate-900 mt-1">{type.display_name}</h4>
                </div>
                <Badge variant={type.is_active ? 'success' : 'neutral'}>
                  {type.is_active ? 'Active' : 'Inactive'}
                </Badge>
              </div>

              <div className="space-y-2 text-xs text-slate-600 border-t border-slate-100 pt-3">
                <div className="flex justify-between">
                  <span className="text-slate-400">Validity:</span>
                  <span className="font-medium text-slate-700">
                    {type.validity_days ? `${type.validity_days} Days` : 'Permanent (No Expiry)'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Max Per Student:</span>
                  <span className="font-medium text-slate-700">
                    {type.max_per_student_lifetime ? '1 (Lifetime Unique)' : 'Multiple Allowed'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Bulk Issue:</span>
                  <span className="font-medium text-slate-700">
                    {type.allow_bulk_issue ? 'Allowed' : 'Prohibited'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Reissue After Expiry:</span>
                  <span className="font-medium text-slate-700">
                    {type.allow_reissue_after_expiry ? 'Allowed' : 'Not Allowed'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Side Effect:</span>
                  <span className="font-medium text-slate-700">
                    {type.status_side_effect === 'STUDENT_LEFT' ? 'Student status -> LEFT' : 'None'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Numbering Format:</span>
                  <span className="font-mono text-slate-700">
                    {type.sequence_prefix}/YYYY-YY/{'0'.repeat(type.sequence_padding)}
                  </span>
                </div>
                {type.requires_inputs && type.requires_inputs.length > 0 && (
                  <div className="pt-1">
                    <span className="text-slate-400 block mb-1">Required Custom Fields:</span>
                    <div className="flex flex-wrap gap-1">
                      {type.requires_inputs.map((inp) => (
                        <span key={inp} className="px-1.5 py-0.5 bg-slate-100 text-slate-700 font-mono text-[10px] rounded">
                          {inp}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="pt-4 border-t border-slate-100 mt-4">
              <button
                type="button"
                onClick={() => handleEdit(type)}
                className="w-full py-2 px-3 text-xs font-semibold text-indigo-600 bg-indigo-50/70 hover:bg-indigo-100 rounded-xl transition"
              >
                Configure Rules
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Edit Modal */}
      {editingType && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-slate-200">
            <h4 className="text-lg font-bold text-slate-900 mb-1">Configure {editingType.display_name}</h4>
            <p className="text-xs text-slate-500 mb-4">Modify issuance parameters and constraints.</p>

            <form onSubmit={handleSave} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Display Name</label>
                <input
                  type="text"
                  value={formData.display_name}
                  onChange={(e) => setFormData({ ...formData, display_name: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Sequence Prefix</label>
                  <input
                    type="text"
                    value={formData.sequence_prefix}
                    onChange={(e) => setFormData({ ...formData, sequence_prefix: e.target.value.toUpperCase() })}
                    className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Padding Digits</label>
                  <input
                    type="number"
                    min="2"
                    max="8"
                    value={formData.sequence_padding}
                    onChange={(e) => setFormData({ ...formData, sequence_padding: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Validity Period (Days)
                </label>
                <input
                  type="number"
                  placeholder="Leave empty for permanent validity"
                  value={formData.validity_days}
                  onChange={(e) => setFormData({ ...formData, validity_days: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                />
                <span className="text-[11px] text-slate-400">Leave blank for lifetime validity (e.g. TC, Migration).</span>
              </div>

              <div className="space-y-2 pt-2">
                <label className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    checked={formData.allow_bulk_issue}
                    disabled={editingType.code === 'TC'}
                    onChange={(e) => setFormData({ ...formData, allow_bulk_issue: e.target.checked })}
                    className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  <span className="text-xs font-medium text-slate-700">Allow Bulk Issuance</span>
                </label>

                <label className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    checked={formData.allow_reissue_after_expiry}
                    onChange={(e) => setFormData({ ...formData, allow_reissue_after_expiry: e.target.checked })}
                    className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  <span className="text-xs font-medium text-slate-700">Allow Re-issue After Expiry</span>
                </label>

                <label className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                    className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  <span className="text-xs font-medium text-slate-700">Active</span>
                </label>
              </div>

              <div className="flex items-center justify-end space-x-3 pt-4 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setEditingType(null)}
                  className="px-4 py-2 text-sm font-semibold text-slate-600 hover:text-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updateMutation.isLoading}
                  className="px-4 py-2 text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-xl transition"
                >
                  {updateMutation.isLoading ? 'Saving...' : 'Save Configuration'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
