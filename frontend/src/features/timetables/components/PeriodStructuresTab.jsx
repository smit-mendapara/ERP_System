import { useState, useEffect } from 'react'
import { timetablesApi } from '../api/timetablesApi'

export default function PeriodStructuresTab() {
  const [academicYears, setAcademicYears] = useState([])
  const [selectedYearId, setSelectedYearId] = useState('')
  const [structures, setStructures] = useState([])
  const [selectedStructure, setSelectedStructure] = useState(null)
  const [loading, setLoading] = useState(false)
  const [statusMessage, setStatusMessage] = useState(null)
  const [errorMessage, setErrorMessage] = useState(null)

  // Modals
  const [isStructureModalOpen, setIsStructureModalOpen] = useState(false)
  const [isPeriodModalOpen, setIsPeriodModalOpen] = useState(false)
  const [editingPeriod, setEditingPeriod] = useState(null)

  // Form states for Structure
  const [structureForm, setStructureForm] = useState({
    name: '',
    is_default: false,
  })

  // Form states for Period
  const [periodForm, setPeriodForm] = useState({
    name: '',
    period_number: 1,
    period_type: 'TEACHING',
    start_time: '08:00',
    end_time: '08:45',
  })

  useEffect(() => {
    loadAcademicYears()
  }, [])

  const loadAcademicYears = async () => {
    try {
      const res = await timetablesApi.getAcademicYears()
      const list = Array.isArray(res) ? res : (res?.data?.results || res?.data || [])
      setAcademicYears(list)
      const active = list.find((y) => y.is_active) || list[0]
      if (active) setSelectedYearId(active.id)
    } catch (err) {
      console.error(err)
    }
  }

  useEffect(() => {
    if (!selectedYearId) return
    loadStructures(selectedYearId)
  }, [selectedYearId])

  const loadStructures = async (yearId) => {
    setLoading(true)
    setErrorMessage(null)
    try {
      const res = await timetablesApi.getPeriodStructures({ academic_year: yearId })
      const list = Array.isArray(res) ? res : (res?.data?.results || res?.data || [])
      setStructures(list)
      if (list.length > 0) {
        setSelectedStructure(list[0])
      } else {
        setSelectedStructure(null)
      }
    } catch (err) {
      setErrorMessage('Failed to load period structures.')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateStructure = async (e) => {
    e.preventDefault()
    setErrorMessage(null)
    try {
      const res = await timetablesApi.createPeriodStructure({
        name: structureForm.name.trim(),
        academic_year: selectedYearId,
        is_default: structureForm.is_default,
      })
      setStatusMessage('Period structure created.')
      setIsStructureModalOpen(false)
      setStructureForm({ name: '', is_default: false })
      await loadStructures(selectedYearId)
      setSelectedStructure(res.data || res)
    } catch (err) {
      const errObj = err.response?.data
      setErrorMessage(typeof errObj === 'object' ? JSON.stringify(errObj) : 'Failed to create structure.')
    }
  }

  const handleSavePeriod = async (e) => {
    e.preventDefault()
    if (!selectedStructure) return
    setErrorMessage(null)

    try {
      if (editingPeriod) {
        await timetablesApi.updatePeriod(editingPeriod.id, {
          period_structure: selectedStructure.id,
          name: periodForm.name.trim(),
          period_number: parseInt(periodForm.period_number, 10),
          period_type: periodForm.period_type,
          start_time: periodForm.start_time,
          end_time: periodForm.end_time,
        })
        setStatusMessage('Period updated.')
      } else {
        await timetablesApi.createPeriod({
          period_structure: selectedStructure.id,
          name: periodForm.name.trim(),
          period_number: parseInt(periodForm.period_number, 10),
          period_type: periodForm.period_type,
          start_time: periodForm.start_time,
          end_time: periodForm.end_time,
        })
        setStatusMessage('Period added.')
      }
      setIsPeriodModalOpen(false)
      setEditingPeriod(null)
      await loadStructures(selectedYearId)
    } catch (err) {
      const errObj = err.response?.data
      setErrorMessage(typeof errObj === 'object' ? JSON.stringify(errObj) : 'Failed to save period.')
    }
  }

  const handleDeletePeriod = async (periodId) => {
    if (!window.confirm('Are you sure you want to delete this period? Any timetable entries in this slot will be affected.')) return
    try {
      await timetablesApi.deletePeriod(periodId)
      setStatusMessage('Period removed.')
      await loadStructures(selectedYearId)
    } catch (err) {
      setErrorMessage(err.response?.data?.error || 'Failed to delete period.')
    }
  }

  const openAddPeriodModal = () => {
    const existingCount = selectedStructure?.periods?.length || 0
    setEditingPeriod(null)
    setPeriodForm({
      name: `Period ${existingCount + 1}`,
      period_number: existingCount + 1,
      period_type: 'TEACHING',
      start_time: '08:00',
      end_time: '08:45',
    })
    setIsPeriodModalOpen(true)
  }

  const openEditPeriodModal = (p) => {
    setEditingPeriod(p)
    setPeriodForm({
      name: p.name,
      period_number: p.period_number,
      period_type: p.period_type,
      start_time: p.start_time,
      end_time: p.end_time,
    })
    setIsPeriodModalOpen(true)
  }

  return (
    <div className="space-y-6">
      {/* Top Header & Year Selector */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div className="w-full sm:w-72">
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
            Academic Year
          </label>
          <select
            value={selectedYearId}
            onChange={(e) => setSelectedYearId(e.target.value)}
            className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
          >
            {academicYears.length === 0 && <option value="">Loading academic years...</option>}
            {academicYears.map((y) => (
              <option key={y.id} value={y.id}>
                {y.name} {y.is_active ? '(Active)' : ''}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          onClick={() => {
            setStructureForm({ name: '', is_default: false })
            setIsStructureModalOpen(true)
          }}
          className="px-4 py-2 text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-xs transition inline-flex items-center gap-2 cursor-pointer"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          New Period Structure
        </button>
      </div>

      {statusMessage && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-xs font-semibold text-emerald-800 flex items-center justify-between">
          <span>{statusMessage}</span>
          <button onClick={() => setStatusMessage(null)} className="text-emerald-600 font-bold ml-2 cursor-pointer">✕</button>
        </div>
      )}
      {errorMessage && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs font-semibold text-red-800 flex items-center justify-between">
          <span>{errorMessage}</span>
          <button onClick={() => setErrorMessage(null)} className="text-red-600 font-bold ml-2 cursor-pointer">✕</button>
        </div>
      )}

      {/* Main Split Layout: Structure List vs Periods Detail */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Structures List */}
        <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 bg-slate-50/50">
            <h3 className="text-sm font-semibold text-slate-800">Period Structures</h3>
            <p className="text-xs text-slate-500">Configured schedules for this academic year</p>
          </div>

          <div className="divide-y divide-slate-100">
            {structures.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-400">
                No period structures found. Create one to get started.
              </div>
            ) : (
              structures.map((s) => (
                <div
                  key={s.id}
                  onClick={() => setSelectedStructure(s)}
                  className={`p-4 cursor-pointer transition ${
                    selectedStructure?.id === s.id
                      ? 'bg-indigo-50/75 border-l-4 border-indigo-600'
                      : 'hover:bg-slate-50 border-l-4 border-transparent'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-semibold text-slate-900">{s.name}</h4>
                    {s.is_default && (
                      <span className="text-[10px] font-semibold text-indigo-700 bg-indigo-100 px-2 py-0.5 rounded-full">
                        Default
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-3 text-xs text-slate-500 mt-1">
                    <span>{s.periods?.length || 0} periods</span>
                    <span>•</span>
                    <span>{s.applicable_classes_details?.length || 0} assigned classes</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right Column: Periods in Selected Structure */}
        <div className="lg:col-span-2 space-y-4">
          {selectedStructure ? (
            <div className="bg-white rounded-xl shadow-xs border border-slate-200 overflow-hidden">
              <div className="px-6 py-4 border-b border-slate-200 bg-slate-50/50 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                    {selectedStructure.name}
                    {selectedStructure.is_default && (
                      <span className="text-xs font-semibold text-indigo-700 bg-indigo-100 px-2.5 py-0.5 rounded-full">
                        Default for Year
                      </span>
                    )}
                  </h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Define daily periods, durations, recess, and lunch breaks
                  </p>
                </div>
                <button
                  type="button"
                  onClick={openAddPeriodModal}
                  className="px-3 py-1.5 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg transition flex items-center gap-1.5 shadow-xs cursor-pointer"
                >
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                  </svg>
                  Add Period / Break
                </button>
              </div>

              {/* Periods Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead className="bg-slate-50 text-slate-600 font-semibold uppercase tracking-wider border-b border-slate-200">
                    <tr>
                      <th className="py-2.5 px-4 w-12 text-center">#</th>
                      <th className="py-2.5 px-4">Period Name</th>
                      <th className="py-2.5 px-4">Type</th>
                      <th className="py-2.5 px-4">Timing</th>
                      <th className="py-2.5 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(!selectedStructure.periods || selectedStructure.periods.length === 0) ? (
                      <tr>
                        <td colSpan={5} className="py-8 text-center text-slate-400">
                          No periods defined yet. Click "Add Period / Break" to build the daily sequence.
                        </td>
                      </tr>
                    ) : (
                      selectedStructure.periods.map((p) => (
                        <tr key={p.id} className="hover:bg-slate-50 transition">
                          <td className="py-3 px-4 text-center font-semibold text-slate-500">
                            {p.period_number}
                          </td>
                          <td className="py-3 px-4 font-semibold text-slate-800">
                            {p.name}
                          </td>
                          <td className="py-3 px-4">
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase tracking-wider ${
                                p.period_type === 'TEACHING'
                                  ? 'text-indigo-700 bg-indigo-50 border border-indigo-200'
                                  : p.period_type === 'BREAK'
                                  ? 'text-amber-700 bg-amber-50 border border-amber-200'
                                  : p.period_type === 'LUNCH'
                                  ? 'text-orange-700 bg-orange-50 border border-orange-200'
                                  : 'text-blue-700 bg-blue-50 border border-blue-200'
                              }`}
                            >
                              {p.period_type_display || p.period_type}
                            </span>
                          </td>
                          <td className="py-3 px-4 font-mono text-slate-600">
                            {p.start_time} - {p.end_time}
                          </td>
                          <td className="py-3 px-4 text-right space-x-2">
                            <button
                              type="button"
                              onClick={() => openEditPeriodModal(p)}
                              className="text-indigo-600 hover:text-indigo-900 font-semibold cursor-pointer"
                            >
                              Edit
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDeletePeriod(p.id)}
                              className="text-red-500 hover:text-red-700 font-semibold cursor-pointer"
                            >
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="bg-white rounded-xl border border-dashed border-slate-200 p-12 text-center text-slate-400">
              Select or create a period structure on the left.
            </div>
          )}
        </div>
      </div>

      {/* Structure Modal */}
      {isStructureModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-xl shadow-xl border border-slate-200 max-w-md w-full overflow-hidden p-6 space-y-4">
            <h3 className="text-lg font-bold text-slate-900">Create Period Structure</h3>
            <form onSubmit={handleCreateStructure} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                  Structure Name <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Standard High School Schedule"
                  value={structureForm.name}
                  onChange={(e) => setStructureForm({ ...structureForm, name: e.target.value })}
                  className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                />
              </div>

              <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-700">
                <input
                  type="checkbox"
                  checked={structureForm.is_default}
                  onChange={(e) => setStructureForm({ ...structureForm, is_default: e.target.checked })}
                  className="rounded text-indigo-600"
                />
                Set as default structure for this academic year
              </label>

              <div className="pt-3 border-t border-slate-200 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setIsStructureModalOpen(false)}
                  className="px-4 py-2 text-sm font-semibold text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-xs cursor-pointer"
                >
                  Create
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Period Modal */}
      {isPeriodModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-xl shadow-xl border border-slate-200 max-w-md w-full overflow-hidden p-6 space-y-4">
            <h3 className="text-lg font-bold text-slate-900">
              {editingPeriod ? 'Edit Period Slot' : 'Add Period Slot'}
            </h3>
            <form onSubmit={handleSavePeriod} className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                    Order Number <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="number"
                    min="1"
                    required
                    value={periodForm.period_number}
                    onChange={(e) => setPeriodForm({ ...periodForm, period_number: e.target.value })}
                    className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                    Period Type
                  </label>
                  <select
                    value={periodForm.period_type}
                    onChange={(e) => setPeriodForm({ ...periodForm, period_type: e.target.value })}
                    className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                  >
                    <option value="TEACHING">Teaching Period</option>
                    <option value="BREAK">Recess / Break</option>
                    <option value="LUNCH">Lunch Break</option>
                    <option value="ASSEMBLY">Morning Assembly</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                  Display Label <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Period 1, Morning Break"
                  value={periodForm.name}
                  onChange={(e) => setPeriodForm({ ...periodForm, name: e.target.value })}
                  className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                    Start Time <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="time"
                    required
                    value={periodForm.start_time}
                    onChange={(e) => setPeriodForm({ ...periodForm, start_time: e.target.value })}
                    className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                    End Time <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="time"
                    required
                    value={periodForm.end_time}
                    onChange={(e) => setPeriodForm({ ...periodForm, end_time: e.target.value })}
                    className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
                  />
                </div>
              </div>

              <div className="pt-3 border-t border-slate-200 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setIsPeriodModalOpen(false)}
                  className="px-4 py-2 text-sm font-semibold text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-xs cursor-pointer"
                >
                  Save Period
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
