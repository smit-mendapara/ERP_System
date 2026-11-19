import { useState, useEffect } from 'react'
import { timetablesApi } from '../api/timetablesApi'

export default function RoomsModal({ isOpen, onClose }) {
  const [rooms, setRooms] = useState([])
  const [loading, setLoading] = useState(false)
  const [editingRoom, setEditingRoom] = useState(null)
  const [formData, setFormData] = useState({
    name: '',
    capacity: '',
    description: '',
  })
  const [statusMessage, setStatusMessage] = useState(null)
  const [errorMessage, setErrorMessage] = useState(null)

  useEffect(() => {
    if (isOpen) {
      loadRooms()
      resetForm()
    }
  }, [isOpen])

  const loadRooms = async () => {
    setLoading(true)
    try {
      const res = await timetablesApi.getRooms()
      setRooms(res.data?.results || res.data || [])
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const resetForm = () => {
    setEditingRoom(null)
    setFormData({ name: '', capacity: '', description: '' })
    setErrorMessage(null)
  }

  const handleEdit = (r) => {
    setEditingRoom(r)
    setFormData({
      name: r.name,
      capacity: r.capacity || '',
      description: r.description || '',
    })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorMessage(null)
    setStatusMessage(null)

    const payload = {
      name: formData.name.trim(),
      capacity: formData.capacity ? parseInt(formData.capacity, 10) : null,
      description: formData.description.trim(),
    }

    try {
      if (editingRoom) {
        await timetablesApi.updateRoom(editingRoom.id, payload)
        setStatusMessage('Room updated.')
      } else {
        await timetablesApi.createRoom(payload)
        setStatusMessage('Room added.')
      }
      resetForm()
      await loadRooms()
    } catch (err) {
      const errObj = err.response?.data
      setErrorMessage(typeof errObj === 'object' ? JSON.stringify(errObj) : 'Failed to save room.')
    }
  }

  const handleToggleActive = async (room) => {
    try {
      await timetablesApi.updateRoom(room.id, { is_active: !room.is_active })
      await loadRooms()
    } catch (err) {
      setErrorMessage('Failed to update room status.')
    }
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4 overflow-y-auto">
      <div className="bg-white rounded-xl shadow-xl border border-slate-200 max-w-2xl w-full max-h-[85vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between bg-slate-50 shrink-0">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Room & Lab Management</h3>
            <p className="text-xs text-slate-500 mt-0.5">Configure physical rooms and facilities for timetable scheduling</p>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 p-1.5 rounded-lg hover:bg-slate-200/50 transition cursor-pointer"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-5 overflow-y-auto grow">
          {statusMessage && (
            <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs font-semibold text-emerald-800">
              {statusMessage}
            </div>
          )}
          {errorMessage && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-xl text-xs font-semibold text-red-800">
              {errorMessage}
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="bg-slate-50 p-4 rounded-xl border border-slate-200 space-y-3">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              {editingRoom ? `Edit Room: ${editingRoom.name}` : 'Add New Room / Lab'}
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                  Room Name / Number <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Room 101, Science Lab A"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                  Seating Capacity (Optional)
                </label>
                <input
                  type="number"
                  min="1"
                  placeholder="e.g. 40"
                  value={formData.capacity}
                  onChange={(e) => setFormData({ ...formData, capacity: e.target.value })}
                  className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                Description / Equipment (Optional)
              </label>
              <input
                type="text"
                placeholder="e.g. Projector equipped, Ground Floor"
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
              />
            </div>

            <div className="flex items-center justify-end gap-2 pt-2">
              {editingRoom && (
                <button
                  type="button"
                  onClick={resetForm}
                  className="px-3.5 py-2 text-xs font-semibold text-slate-600 bg-slate-200 rounded-lg hover:bg-slate-300 transition cursor-pointer"
                >
                  Cancel Edit
                </button>
              )}
              <button
                type="submit"
                className="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-xs transition cursor-pointer"
              >
                {editingRoom ? 'Update Room' : 'Add Room'}
              </button>
            </div>
          </form>

          {/* Rooms Table */}
          <div className="border border-slate-200 rounded-xl overflow-hidden">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-slate-50 text-slate-600 font-semibold uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="py-2.5 px-3">Room Name</th>
                  <th className="py-2.5 px-3">Capacity</th>
                  <th className="py-2.5 px-3">Description</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rooms.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="py-6 text-center text-slate-400">
                      No rooms registered yet.
                    </td>
                  </tr>
                ) : (
                  rooms.map((r) => (
                    <tr key={r.id} className="hover:bg-slate-50 transition">
                      <td className="py-2.5 px-3 font-semibold text-slate-800">{r.name}</td>
                      <td className="py-2.5 px-3 text-slate-600">{r.capacity || '-'}</td>
                      <td className="py-2.5 px-3 text-slate-500 truncate max-w-xs">{r.description || '-'}</td>
                      <td className="py-2.5 px-3">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                            r.is_active ? 'text-emerald-700 bg-emerald-50' : 'text-slate-500 bg-slate-100'
                          }`}
                        >
                          {r.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-right space-x-2">
                        <button
                          type="button"
                          onClick={() => handleEdit(r)}
                          className="text-indigo-600 hover:text-indigo-900 font-semibold cursor-pointer"
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => handleToggleActive(r)}
                          className={`font-semibold cursor-pointer ${r.is_active ? 'text-amber-600 hover:text-amber-800' : 'text-emerald-600 hover:text-emerald-800'}`}
                        >
                          {r.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3.5 border-t border-slate-200 flex justify-end bg-slate-50 shrink-0">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-semibold text-slate-600 hover:text-slate-800 bg-slate-100 hover:bg-slate-200 rounded-lg transition cursor-pointer"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
