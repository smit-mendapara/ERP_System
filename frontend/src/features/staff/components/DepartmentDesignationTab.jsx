import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import staffApi from '../api/staffApi'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import Modal from '@/components/ui/AppModal'
import Input from '@/components/ui/AppInput'
import Alert from '@/components/ui/AppAlert'

import AppSelect from '@/components/ui/AppSelect'
export default function DepartmentDesignationTab() {
  const queryClient = useQueryClient()
  const [activeSubTab, setActiveSubTab] = useState('departments') // 'departments' or 'designations'

  // Department state
  const [deptModalOpen, setDeptModalOpen] = useState(false)
  const [editingDept, setEditingDept] = useState(null)
  const [deptForm, setDeptForm] = useState({ name: '', code: '', description: '', is_active: true })

  // Designation state
  const [desigModalOpen, setDesigModalOpen] = useState(false)
  const [editingDesig, setEditingDesig] = useState(null)
  const [desigForm, setDesigForm] = useState({ name: '', code: '', department: '', description: '', is_active: true })

  const [message, setMessage] = useState({ type: '', text: '' })

  const { data: departments = [], isLoading: deptsLoading } = useQuery({
    queryKey: ['staff-departments'],
    queryFn: () => staffApi.getDepartments(),
  })

  const { data: designations = [], isLoading: desigsLoading } = useQuery({
    queryKey: ['staff-designations'],
    queryFn: () => staffApi.getDesignations(),
  })

  // Department Mutations
  const saveDeptMutation = useMutation({
    mutationFn: (data) => {
      if (editingDept) return staffApi.updateDepartment(editingDept.id, data)
      return staffApi.createDepartment(data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['staff-departments'])
      setMessage({ type: 'success', text: editingDept ? 'Department updated!' : 'Department created!' })
      setDeptModalOpen(false)
      setTimeout(() => setMessage({ type: '', text: '' }), 3000)
    },
    onError: (err) => {
      const detail = err.response?.data
      setMessage({ type: 'danger', text: typeof detail === 'object' ? JSON.stringify(detail) : err.message })
    },
  })

  const toggleDeptStatus = useMutation({
    mutationFn: ({ id, is_active }) => staffApi.updateDepartment(id, { is_active }),
    onSuccess: () => queryClient.invalidateQueries(['staff-departments']),
  })

  // Designation Mutations
  const saveDesigMutation = useMutation({
    mutationFn: (data) => {
      const payload = { ...data, department: data.department || null }
      if (editingDesig) return staffApi.updateDesignation(editingDesig.id, payload)
      return staffApi.createDesignation(payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['staff-designations'])
      setMessage({ type: 'success', text: editingDesig ? 'Designation updated!' : 'Designation created!' })
      setDesigModalOpen(false)
      setTimeout(() => setMessage({ type: '', text: '' }), 3000)
    },
    onError: (err) => {
      const detail = err.response?.data
      setMessage({ type: 'danger', text: typeof detail === 'object' ? JSON.stringify(detail) : err.message })
    },
  })

  const toggleDesigStatus = useMutation({
    mutationFn: ({ id, is_active }) => staffApi.updateDesignation(id, { is_active }),
    onSuccess: () => queryClient.invalidateQueries(['staff-designations']),
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-lg font-bold text-foreground">Departments & Designations</h2>
          <p className="text-sm text-muted-foreground">
            Manage academic and administrative departments and job designation titles. Safe deactivation preserves historical staff data.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {activeSubTab === 'departments' ? (
            <Button
              onClick={() => {
                setEditingDept(null)
                setDeptForm({ name: '', code: '', description: '', is_active: true })
                setDeptModalOpen(true)
              }}
              size="sm"
            >
              + Add Department
            </Button>
          ) : (
            <Button
              onClick={() => {
                setEditingDesig(null)
                setDesigForm({ name: '', code: '', department: '', description: '', is_active: true })
                setDesigModalOpen(true)
              }}
              size="sm"
            >
              + Add Designation
            </Button>
          )}
        </div>
      </div>

      {message.text && <Alert variant={message.type}>{message.text}</Alert>}

      {/* Sub-tabs */}
      <div className="flex border-b border-border gap-4">
        <button
          onClick={() => setActiveSubTab('departments')}
          className={`py-2 px-1 text-sm font-semibold border-b-2 cursor-pointer ${
            activeSubTab === 'departments'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Departments ({departments.length})
        </button>
        <button
          onClick={() => setActiveSubTab('designations')}
          className={`py-2 px-1 text-sm font-semibold border-b-2 cursor-pointer ${
            activeSubTab === 'designations'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Designations ({designations.length})
        </button>
      </div>

      {activeSubTab === 'departments' ? (
        <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs">
          <table className="w-full text-left text-sm text-foreground">
            <thead className="bg-muted/50 border-b border-border text-xs font-semibold text-muted-foreground uppercase">
              <tr>
                <th className="px-5 py-3">Department Name</th>
                <th className="px-5 py-3">Code</th>
                <th className="px-5 py-3">Staff Count</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {deptsLoading ? (
                <tr>
                  <td colSpan={5} className="text-center py-8 text-muted-foreground">Loading...</td>
                </tr>
              ) : departments.length === 0 ? (
                <tr>
                  <td colSpan={5} className="text-center py-8 text-muted-foreground">No departments found.</td>
                </tr>
              ) : (
                departments.map((d) => (
                  <tr key={d.id} className="hover:bg-muted/50">
                    <td className="px-5 py-3.5 font-medium text-foreground">
                      <div>{d.name}</div>
                      {d.description && <div className="text-xs text-muted-foreground font-normal">{d.description}</div>}
                    </td>
                    <td className="px-5 py-3.5 font-mono text-xs">{d.code}</td>
                    <td className="px-5 py-3.5 font-medium">{d.staff_count ?? 0} members</td>
                    <td className="px-5 py-3.5">
                      {d.is_active ? <Badge variant="success">Active</Badge> : <Badge variant="danger">Inactive</Badge>}
                    </td>
                    <td className="px-5 py-3.5 text-right space-x-2">
                      <button
                        onClick={() => {
                          setEditingDept(d)
                          setDeptForm({ name: d.name, code: d.code, description: d.description || '', is_active: d.is_active })
                          setDeptModalOpen(true)
                        }}
                        className="text-primary hover:text-primary text-xs font-semibold cursor-pointer"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => toggleDeptStatus.mutate({ id: d.id, is_active: !d.is_active })}
                        className={`text-xs font-semibold cursor-pointer ${
                          d.is_active ? 'text-amber-600 hover:text-amber-800' : 'text-primary hover:text-primary'
                        }`}
                      >
                        {d.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs">
          <table className="w-full text-left text-sm text-foreground">
            <thead className="bg-muted/50 border-b border-border text-xs font-semibold text-muted-foreground uppercase">
              <tr>
                <th className="px-5 py-3">Designation Title</th>
                <th className="px-5 py-3">Code</th>
                <th className="px-5 py-3">Department</th>
                <th className="px-5 py-3">Staff Count</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {desigsLoading ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-muted-foreground">Loading...</td>
                </tr>
              ) : designations.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-muted-foreground">No designations found.</td>
                </tr>
              ) : (
                designations.map((desig) => (
                  <tr key={desig.id} className="hover:bg-muted/50">
                    <td className="px-5 py-3.5 font-medium text-foreground">
                      <div>{desig.name}</div>
                      {desig.description && <div className="text-xs text-muted-foreground font-normal">{desig.description}</div>}
                    </td>
                    <td className="px-5 py-3.5 font-mono text-xs">{desig.code || '—'}</td>
                    <td className="px-5 py-3.5 font-medium text-muted-foreground">
                      {desig.department_name ? (
                        <span className="px-2 py-0.5 bg-muted border border-border rounded text-xs font-medium text-foreground">
                          {desig.department_name}
                        </span>
                      ) : (
                        <span className="text-xs text-muted-foreground">Institution-wide</span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 font-medium">{desig.staff_count ?? 0} members</td>
                    <td className="px-5 py-3.5">
                      {desig.is_active ? <Badge variant="success">Active</Badge> : <Badge variant="danger">Inactive</Badge>}
                    </td>
                    <td className="px-5 py-3.5 text-right space-x-2">
                      <button
                        onClick={() => {
                          setEditingDesig(desig)
                          setDesigForm({
                            name: desig.name,
                            code: desig.code || '',
                            department: desig.department || '',
                            description: desig.description || '',
                            is_active: desig.is_active,
                          })
                          setDesigModalOpen(true)
                        }}
                        className="text-primary hover:text-primary text-xs font-semibold cursor-pointer"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => toggleDesigStatus.mutate({ id: desig.id, is_active: !desig.is_active })}
                        className={`text-xs font-semibold cursor-pointer ${
                          desig.is_active ? 'text-amber-600 hover:text-amber-800' : 'text-primary hover:text-primary'
                        }`}
                      >
                        {desig.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Department Modal */}
      <Modal
        isOpen={deptModalOpen}
        onClose={() => setDeptModalOpen(false)}
        title={editingDept ? 'Edit Department' : 'Create Department'}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault()
            saveDeptMutation.mutate(deptForm)
          }}
          className="space-y-4"
        >
          <Input
            label="Department Name"
            value={deptForm.name}
            onChange={(e) => setDeptForm({ ...deptForm, name: e.target.value })}
            placeholder="e.g. Science, Mathematics, Physical Education"
            required
          />
          <Input
            label="Department Code"
            value={deptForm.code}
            onChange={(e) => setDeptForm({ ...deptForm, code: e.target.value.toUpperCase() })}
            placeholder="e.g. SCI, MATH"
            required
          />
          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Description</label>
            <textarea
              rows={3}
              value={deptForm.description}
              onChange={(e) => setDeptForm({ ...deptForm, description: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5"
              placeholder="Scope of department..."
            />
          </div>
          <div className="flex justify-end gap-3 pt-3 border-t border-border">
            <Button type="button" variant="secondary" onClick={() => setDeptModalOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={saveDeptMutation.isPending}>
              {saveDeptMutation.isPending ? 'Saving...' : editingDept ? 'Save Changes' : 'Create Department'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Designation Modal */}
      <Modal
        isOpen={desigModalOpen}
        onClose={() => setDesigModalOpen(false)}
        title={editingDesig ? 'Edit Designation' : 'Create Designation'}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault()
            saveDesigMutation.mutate(desigForm)
          }}
          className="space-y-4"
        >
          <Input
            label="Designation Title"
            value={desigForm.name}
            onChange={(e) => setDesigForm({ ...desigForm, name: e.target.value })}
            placeholder="e.g. Senior Teacher, Head of Department"
            required
          />
          <Input
            label="Code (Optional)"
            value={desigForm.code}
            onChange={(e) => setDesigForm({ ...desigForm, code: e.target.value.toUpperCase() })}
            placeholder="e.g. SR_TCH"
          />
          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Parent Department (Optional)</label>
            <AppSelect
              value={desigForm.department}
              onChange={(e) => setDesigForm({ ...desigForm, department: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background"
            >
              <option value="">— None (Institution-wide) —</option>
              {departments.filter(d => d.is_active).map((d) => (
                <option key={d.id} value={d.id}>{d.name} ({d.code})</option>
              ))}
            </AppSelect>
          </div>
          <div>
            <label className="block text-sm font-medium text-foreground mb-1">Description</label>
            <textarea
              rows={3}
              value={desigForm.description}
              onChange={(e) => setDesigForm({ ...desigForm, description: e.target.value })}
              className="w-full text-sm rounded-lg border border-border p-2.5"
              placeholder="Responsibilities or eligibility..."
            />
          </div>
          <div className="flex justify-end gap-3 pt-3 border-t border-border">
            <Button type="button" variant="secondary" onClick={() => setDesigModalOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={saveDesigMutation.isPending}>
              {saveDesigMutation.isPending ? 'Saving...' : editingDesig ? 'Save Changes' : 'Create Designation'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

