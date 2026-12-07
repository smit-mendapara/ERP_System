import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import feesApi from '../api/feesApi'
import showToast from '@/utils/toast'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'

export default function FeeHeadsTab({ canEdit }) {
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [description, setDescription] = useState('')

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
      showToast.success('Fee head created successfully.')
    },
    onError: (err) => showToast.error(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed to create fee head.')),
  })

  const toggleMutation = useMutation({
    mutationFn: ({ id, is_active }) => feesApi.updateFeeHead(id, { is_active }),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['fee-heads'] })
      showToast.success(`Fee head ${res?.is_active ? 'activated' : 'deactivated'}.`)
    },
    onError: (err) => showToast.error(err.response?.data?.detail || 'Failed to update fee head status.'),
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!name.trim()) return
    createMutation.mutate({ name: name.trim(), code: code.trim(), description: description.trim() })
  }

  return (
    <div className="space-y-6">
      {canEdit && (
        <form onSubmit={handleSubmit} className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-4">
          <h3 className="font-bold text-foreground text-sm">Add Custom Fee Head</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              type="text"
              placeholder="Name (e.g. Robotics Lab)"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              className="px-3 py-2 text-xs border border-border rounded-lg"
            />
            <input
              type="text"
              placeholder="Slug code (optional)"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className="px-3 py-2 text-xs border border-border rounded-lg"
            />
            <input
              type="text"
              placeholder="Description (optional)"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="px-3 py-2 text-xs border border-border rounded-lg"
            />
          </div>
          <Button type="submit" disabled={createMutation.isPending}>
            {createMutation.isPending ? 'Creating...' : 'Create Fee Head'}
          </Button>
        </form>
      )}

      <div className="bg-background rounded-2xl border border-border shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-xs text-muted-foreground">Loading fee heads...</div>
        ) : (
          <table className="w-full text-left text-xs text-foreground">
            <thead className="bg-muted/50 border-b border-border uppercase text-[11px] font-bold text-muted-foreground">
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
                  <td className="py-3 px-4 font-semibold text-foreground">{h.name}</td>
                  <td className="py-3 px-4 font-mono text-muted-foreground">{h.code}</td>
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
                        className="text-xs font-semibold text-primary hover:text-primary cursor-pointer"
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
