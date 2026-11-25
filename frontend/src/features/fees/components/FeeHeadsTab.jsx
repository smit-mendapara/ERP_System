import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import feesApi from '../api/feesApi'
import Button from '../../../components/ui/Button'
import Badge from '../../../components/ui/Badge'

export default function FeeHeadsTab({ canEdit }) {
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState('')

  const { data: heads = [], isLoading } = useQuery({
    queryKey: ['fee-heads'],
    queryFn: feesApi.getFeeHeads,
  })

  const createMutation = useMutation({
    mutationFn: (payload) => feesApi.createFeeHead(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fee-heads'] })
      setName('')
      setCode('')
      setDescription('')
      setError('')
    },
    onError: (err) => setError(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed')),
  })

  const toggleMutation = useMutation({
    mutationFn: ({ id, is_active }) => feesApi.updateFeeHead(id, { is_active }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['fee-heads'] }),
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!name.trim()) return
    createMutation.mutate({ name: name.trim(), code: code.trim(), description: description.trim() })
  }

  return (
    <div className="space-y-6">
      {canEdit && (
        <form onSubmit={handleSubmit} className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs space-y-4">
          <h3 className="font-bold text-slate-900 text-sm">Add Custom Fee Head</h3>
          {error && <p className="text-xs text-rose-600">{error}</p>}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              type="text"
              placeholder="Name (e.g. Robotics Lab)"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              className="px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
            <input
              type="text"
              placeholder="Slug code (optional)"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className="px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
            <input
              type="text"
              placeholder="Description (optional)"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
          </div>
          <Button type="submit" disabled={createMutation.isPending}>
            {createMutation.isPending ? 'Creating...' : 'Create Fee Head'}
          </Button>
        </form>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-xs text-slate-500">Loading fee heads...</div>
        ) : (
          <table className="w-full text-left text-xs text-slate-700">
            <thead className="bg-slate-50 border-b border-slate-200 uppercase text-[11px] font-bold text-slate-500">
              <tr>
                <th className="py-3 px-4">Name</th>
                <th className="py-3 px-4">Code</th>
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Status</th>
                {canEdit && <th className="py-3 px-4 text-right">Action</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {heads.map((h) => (
                <tr key={h.id}>
                  <td className="py-3 px-4 font-semibold text-slate-900">{h.name}</td>
                  <td className="py-3 px-4 font-mono text-slate-500">{h.code}</td>
                  <td className="py-3 px-4">
                    <Badge variant={h.is_system ? 'primary' : 'neutral'}>
                      {h.is_system ? 'System Seeded' : 'Custom'}
                    </Badge>
                  </td>
                  <td className="py-3 px-4">
                    <Badge variant={h.is_active ? 'success' : 'danger'}>
                      {h.is_active ? 'Active' : 'Inactive'}
                    </Badge>
                  </td>
                  {canEdit && (
                    <td className="py-3 px-4 text-right">
                      <button
                        type="button"
                        onClick={() => toggleMutation.mutate({ id: h.id, is_active: !h.is_active })}
                        className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 cursor-pointer"
                      >
                        {h.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
