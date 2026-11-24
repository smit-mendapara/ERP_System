import React, { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { promotionsApi } from '../api/promotionsApi'
import CreateAcademicYearModal from '../components/CreateAcademicYearModal'
import PromotionPreviewModal from '../components/PromotionPreviewModal'
import RollNumberReshuffleModal from '../components/RollNumberReshuffleModal'
import GraduateClassModal from '../components/GraduateClassModal'

export default function PromotionDashboardPage() {
  const navigate = useNavigate()

  // State
  const [academicYears, setAcademicYears] = useState([])
  const [selectedSourceYearId, setSelectedSourceYearId] = useState('')
  const [selectedDestYearId, setSelectedDestYearId] = useState('')
  const [transitions, setTransitions] = useState([])
  const [activeTransition, setActiveTransition] = useState(null)
  const [classProgress, setClassProgress] = useState([])
  const [destinationClasses, setDestinationClasses] = useState([])

  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)
  const [successMsg, setSuccessMsg] = useState(null)

  // Modals
  const [isCreateYearModalOpen, setIsCreateYearModalOpen] = useState(false)
  const [isPreviewModalOpen, setIsPreviewModalOpen] = useState(false)
  const [previewSummary, setPreviewSummary] = useState(null)
  const [isConfirmingWholeSchool, setIsConfirmingWholeSchool] = useState(false)

  const [reshuffleClass, setReshuffleClass] = useState(null)
  const [reshuffleSections, setReshuffleSections] = useState([])
  const [isReshuffleModalOpen, setIsReshuffleModalOpen] = useState(false)
  const [graduationClassRecord, setGraduationClassRecord] = useState(null)

  // 1. Initial Load of Academic Years and Transitions
  useEffect(() => {
    loadInitialData()
  }, [])

  const loadInitialData = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const [years, transList] = await Promise.all([
        promotionsApi.getAcademicYears(),
        promotionsApi.getTransitions(),
      ])
      setAcademicYears(years)
      setTransitions(transList)

      // Set default source year (active year if exists, else first)
      const activeYear = years.find((y) => y.is_active) || years[0]
      if (activeYear) {
        setSelectedSourceYearId(activeYear.id)
        // Find if there is an existing transition from this source year
        const existing = transList.find((t) => t.source_academic_year === activeYear.id)
        if (existing) {
          setSelectedDestYearId(existing.destination_academic_year)
          setActiveTransition(existing)
        }
      }
    } catch (err) {
      console.error(err)
      setError('Failed to load promotion dashboard data.')
    } finally {
      setIsLoading(false)
    }
  }

  // 2. When active transition changes, load class progress and target classes
  useEffect(() => {
    if (activeTransition) {
      loadTransitionDetails(activeTransition.id, activeTransition.destination_academic_year)
    } else {
      setClassProgress([])
      setDestinationClasses([])
    }
  }, [activeTransition])

  const loadTransitionDetails = async (transitionId, destYearId) => {
    try {
      const [progress, destClasses] = await Promise.all([
        promotionsApi.getTransitionProgress(transitionId),
        promotionsApi.getAcademicClasses(destYearId),
      ])
      setClassProgress(progress)
      setDestinationClasses(destClasses)
    } catch (err) {
      console.error(err)
      setError('Failed to load transition progress.')
    }
  }

  // 3. Handle Initialize or Select Transition
  const handleSelectOrCreateTransition = async (sourceId, destId) => {
    if (!sourceId || !destId) return
    setError(null)
    setSuccessMsg(null)
    setIsLoading(true)
    try {
      const transition = await promotionsApi.createTransition({
        source_academic_year_id: sourceId,
        destination_academic_year_id: destId,
      })
      setActiveTransition(transition)
      // update transitions list
      const updated = await promotionsApi.getTransitions()
      setTransitions(updated)
      setSuccessMsg(`Active transition session loaded: ${transition.source_academic_year_name} -> ${transition.destination_academic_year_name}`)
    } catch (err) {
      const msg = err.response?.data?.detail || err.response?.data?.non_field_errors || err.message
      setError(typeof msg === 'object' ? JSON.stringify(msg) : msg)
    } finally {
      setIsLoading(false)
    }
  }

  // Handle creating new destination year inline
  const handleCreateDestinationYear = async (payload) => {
    const newYear = await promotionsApi.createDestinationAcademicYear(payload)
    const years = await promotionsApi.getAcademicYears()
    setAcademicYears(years)
    setSelectedDestYearId(newYear.id)
    await handleSelectOrCreateTransition(selectedSourceYearId, newYear.id)
  }

  // Handle Whole School Promotion Preview
  const handlePreviewWholeSchool = async () => {
    if (!activeTransition) return
    setError(null)
    try {
      const summary = await promotionsApi.previewWholeSchoolPromotion(activeTransition.id)
      setPreviewSummary(summary)
      setIsPreviewModalOpen(true)
    } catch (err) {
      setError(err.response?.data?.detail || err.message)
    }
  }

  const handleConfirmWholeSchool = async () => {
    if (!activeTransition) return
    setIsConfirmingWholeSchool(true)
    setError(null)
    try {
      await promotionsApi.confirmWholeSchoolPromotion(activeTransition.id)
      setIsPreviewModalOpen(false)
      setSuccessMsg('Whole-school promotion successfully confirmed and enacted!')
      // Reload transition and progress
      const refreshed = await promotionsApi.getTransition(activeTransition.id)
      setActiveTransition(refreshed)
      await loadTransitionDetails(refreshed.id, refreshed.destination_academic_year)
    } catch (err) {
      setError(err.response?.data?.detail || err.message)
    } finally {
      setIsConfirmingWholeSchool(false)
    }
  }

  // Handle Open Reshuffle Modal for a class
  const handleOpenReshuffle = async (cls) => {
    setReshuffleClass(cls)
    try {
      // Find matching destination academic class
      const matchingDestClass = destinationClasses.find(
        (dc) => (dc.class_grade_name || dc.name) === cls.grade_name
      ) || destinationClasses[0]

      if (matchingDestClass) {
        const secs = await promotionsApi.getSections(matchingDestClass.id)
        setReshuffleSections(secs)
      } else {
        setReshuffleSections([])
      }
      setIsReshuffleModalOpen(true)
    } catch (err) {
      setError('Failed to load class sections for reshuffle.')
    }
  }

  // Aggregate Metrics
  const totalStudents = classProgress.reduce((sum, c) => sum + (c.total_students || 0), 0)
  const totalFinalized = classProgress.reduce((sum, c) => sum + (c.finalized_count || 0), 0)
  const totalPending = classProgress.reduce((sum, c) => sum + (c.pending_count || 0), 0)
  const totalPromoted = classProgress.reduce((sum, c) => sum + (c.promoted_count || 0), 0)
  const totalRetained = classProgress.reduce((sum, c) => sum + (c.retained_count || 0), 0)
  const totalTransferred = classProgress.reduce((sum, c) => sum + (c.transferred_count || 0), 0)
  const totalWithdrawn = classProgress.reduce((sum, c) => sum + (c.withdrawn_count || 0), 0)

  const progressPercentage = totalStudents > 0 ? Math.round((totalFinalized / totalStudents) * 100) : 0

  const selectedSourceYear = academicYears.find((y) => y.id === selectedSourceYearId)

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Promotion Management</h1>
          <p className="text-sm text-slate-500">
            End-of-year academic transition, student placements, roll-number reshuffling, and permanent history
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <Link
            to="/promotions/history"
            className="px-4 py-2 text-sm font-semibold text-slate-700 bg-white border border-slate-200 rounded-xl hover:bg-slate-50 shadow-2xs transition flex items-center"
          >
            <svg className="w-4 h-4 mr-2 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            Audit History & Reports
          </Link>
          {activeTransition && (
            <Link
              to={`/promotions/process?transition=${activeTransition.id}`}
              className="px-4 py-2 text-sm font-semibold text-white bg-indigo-600 rounded-xl hover:bg-indigo-700 shadow-xs transition flex items-center"
            >
              <svg className="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
              Process Placements
            </Link>
          )}
        </div>
      </div>

      {/* Notifications */}
      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-700 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-red-500 hover:text-red-700 text-xs font-semibold">
            Dismiss
          </button>
        </div>
      )}
      {successMsg && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-sm text-emerald-700 flex items-center justify-between">
          <span>{successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} className="text-emerald-500 hover:text-emerald-700 text-xs font-semibold">
            Dismiss
          </button>
        </div>
      )}

      {/* Academic Year Transition Selection Card */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-2xs p-5">
        <h2 className="text-base font-bold text-slate-900 mb-4 flex items-center">
          <svg className="w-5 h-5 mr-2 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
          </svg>
          Academic-Year Transition Setup
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Source Academic Year (Current Session)
            </label>
            <select
              value={selectedSourceYearId}
              onChange={(e) => {
                setSelectedSourceYearId(e.target.value)
                setActiveTransition(null)
              }}
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 outline-none transition"
            >
              <option value="">Select source year...</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active Session)' : ''}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Destination Academic Year (Upcoming Session)
            </label>
            <select
              value={selectedDestYearId}
              onChange={(e) => setSelectedDestYearId(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 outline-none transition"
            >
              <option value="">Select target year...</option>
              {academicYears
                .filter((y) => y.id !== selectedSourceYearId)
                .map((y) => (
                  <option key={y.id} value={y.id}>
                    {y.name} {!y.is_active ? '(Upcoming - Inactive)' : ''}
                  </option>
                ))}
            </select>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => handleSelectOrCreateTransition(selectedSourceYearId, selectedDestYearId)}
              disabled={!selectedSourceYearId || !selectedDestYearId || isLoading}
              className="flex-1 px-4 py-2 text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 rounded-xl shadow-xs transition"
            >
              {activeTransition ? 'Switch Session' : 'Start Transition'}
            </button>
            <button
              type="button"
              onClick={() => setIsCreateYearModalOpen(true)}
              className="px-3 py-2 text-sm font-semibold text-indigo-700 bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 rounded-xl transition whitespace-nowrap"
              title="Add Next Academic Year"
            >
              + New Year
            </button>
          </div>
        </div>

        {activeTransition && (
          <div className="mt-4 pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center space-x-3 text-slate-600">
              <span>
                Active Session: <strong>{activeTransition.source_academic_year_name}</strong> &rarr; <strong>{activeTransition.destination_academic_year_name}</strong>
              </span>
              <span className={`px-2 py-0.5 rounded-full font-semibold ${
                activeTransition.status === 'COMPLETED' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'
              }`}>
                {activeTransition.status === 'COMPLETED' ? 'Promotion Completed' : 'Promotion In Progress'}
              </span>
            </div>
            {activeTransition.finalized_at && (
              <span className="text-slate-400">
                Completed on {new Date(activeTransition.finalized_at).toLocaleDateString()}
              </span>
            )}
          </div>
        )}
      </div>

      {activeTransition ? (
        <>
          {/* Progress Overview & Metrics */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xs p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-slate-900">Overall School Promotion Progress</h3>
                <p className="text-xs text-slate-500">
                  {totalFinalized} of {totalStudents} students finalized ({progressPercentage}%)
                </p>
              </div>
              <div className="flex items-center space-x-2">
                <button
                  onClick={handlePreviewWholeSchool}
                  disabled={totalStudents === 0}
                  className="px-4 py-2 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-200 rounded-xl transition"
                >
                  Whole-School Review
                </button>
              </div>
            </div>

            {/* Progress Bar */}
            <div className="w-full bg-slate-100 rounded-full h-3 overflow-hidden border border-slate-200">
              <div
                className={`h-full transition-all duration-500 rounded-full ${
                  progressPercentage === 100 ? 'bg-emerald-500' : 'bg-indigo-600'
                }`}
                style={{ width: `${progressPercentage}%` }}
              />
            </div>

            {/* Metric Cards */}
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 pt-2">
              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
                <span className="text-[11px] font-semibold text-slate-500 uppercase">Total Students</span>
                <p className="text-2xl font-bold text-slate-900 mt-1">{totalStudents}</p>
              </div>
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl">
                <span className="text-[11px] font-semibold text-emerald-700 uppercase">Promoted</span>
                <p className="text-2xl font-bold text-emerald-800 mt-1">{totalPromoted}</p>
              </div>
              <div className="p-3 bg-blue-50 border border-blue-200 rounded-xl">
                <span className="text-[11px] font-semibold text-blue-700 uppercase">Retained</span>
                <p className="text-2xl font-bold text-blue-800 mt-1">{totalRetained}</p>
              </div>
              <div className="p-3 bg-purple-50 border border-purple-200 rounded-xl">
                <span className="text-[11px] font-semibold text-purple-700 uppercase">Transferred</span>
                <p className="text-2xl font-bold text-purple-800 mt-1">{totalTransferred}</p>
              </div>
              <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl">
                <span className="text-[11px] font-semibold text-rose-700 uppercase">Withdrawn</span>
                <p className="text-2xl font-bold text-rose-800 mt-1">{totalWithdrawn}</p>
              </div>
              <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl">
                <span className="text-[11px] font-semibold text-amber-700 uppercase">Pending</span>
                <p className="text-2xl font-bold text-amber-800 mt-1">{totalPending}</p>
              </div>
            </div>
          </div>

          {/* Class-wise Promotion Progress Table */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xs overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-slate-900">Class-Wise Promotion Progress</h3>
                <p className="text-xs text-slate-500">Track and process promotions sequentially grade by grade</p>
              </div>
              <span className="text-xs text-slate-400 font-medium">
                {classProgress.length} Classes in {activeTransition.source_academic_year_name}
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-xs text-left">
                <thead className="bg-slate-50 text-slate-700 font-semibold uppercase tracking-wider text-[11px]">
                  <tr>
                    <th className="px-4 py-3">Class / Grade</th>
                    <th className="px-4 py-3 text-center">Total Students</th>
                    <th className="px-4 py-3 text-center">Finalized</th>
                    <th className="px-4 py-3 text-center">Pending</th>
                    <th className="px-4 py-3">Decisions Breakdown</th>
                    <th className="px-4 py-3 text-center">Status</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {classProgress.map((cls) => {
                    const clsPct = cls.total_students > 0 ? Math.round((cls.finalized_count / cls.total_students) * 100) : 0
                    return (
                      <tr key={cls.academic_class_id} className="hover:bg-slate-50/60 transition">
                        <td className="px-4 py-3 font-bold text-slate-900 text-sm">
                          {cls.class_name}
                        </td>
                        <td className="px-4 py-3 text-center font-semibold text-slate-800">
                          {cls.total_students}
                        </td>
                        <td className="px-4 py-3 text-center font-semibold text-emerald-700">
                          {cls.finalized_count}
                        </td>
                        <td className="px-4 py-3 text-center font-semibold text-amber-700">
                          {cls.pending_count}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center space-x-2 text-[11px]">
                            <span className="text-emerald-700 font-medium">{cls.promoted_count} Promoted</span>
                            <span className="text-slate-300">|</span>
                            <span className="text-blue-700 font-medium">{cls.retained_count} Retained</span>
                            <span className="text-slate-300">|</span>
                            <span className="text-purple-700 font-medium">{cls.transferred_count} Transferred</span>
                            <span className="text-slate-300">|</span>
                            <span className="text-rose-700 font-medium">{cls.withdrawn_count} Withdrawn</span>
                            {cls.graduated_count > 0 && (
                              <>
                                <span className="text-slate-300">|</span>
                                <span className="text-teal-700 font-medium">{cls.graduated_count} Graduated</span>
                              </>
                            )}
                          </div>
                          <div className="w-36 bg-slate-100 rounded-full h-1.5 mt-1 overflow-hidden">
                            <div
                              className="bg-indigo-600 h-full rounded-full"
                              style={{ width: `${clsPct}%` }}
                            />
                          </div>
                        </td>
                        <td className="px-4 py-3 text-center">
                          <span className={`inline-block px-2.5 py-1 rounded-full text-[11px] font-semibold ${
                            cls.status === 'Completed'
                              ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                              : cls.status === 'In Progress'
                              ? 'bg-blue-100 text-blue-800 border border-blue-200'
                              : 'bg-slate-100 text-slate-600 border border-slate-200'
                          }`}>
                            {cls.status}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end space-x-2">
                            <button
                              type="button"
                              onClick={() => setGraduationClassRecord(cls)}
                              className="px-3 py-1.5 text-xs font-semibold text-emerald-700 bg-emerald-50 hover:bg-emerald-100 rounded-lg border border-emerald-200 transition whitespace-nowrap shadow-xs"
                              title="Graduate all students in this class directly to an Alumni cohort"
                            >
                              Graduation (Alumni)
                            </button>
                            <Link
                              to={`/promotions/process?transition=${activeTransition.id}&class=${cls.academic_class_id}`}
                              className="px-3 py-1.5 text-xs font-semibold text-indigo-700 bg-indigo-50 hover:bg-indigo-100 rounded-lg border border-indigo-200 transition"
                            >
                              Process Promotion
                            </Link>
                            <button
                              type="button"
                              onClick={() => handleOpenReshuffle(cls)}
                              className="px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:text-slate-800 hover:bg-slate-100 rounded-lg border border-slate-200 transition"
                              title="Reshuffle roll numbers for this grade's target sections"
                            >
                              Roll Numbers
                            </button>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                  {classProgress.length === 0 && (
                    <tr>
                      <td colSpan={7} className="py-8 text-center text-slate-400">
                        No academic classes found in source year.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-2xs p-12 text-center space-y-3">
          <div className="h-12 w-12 bg-indigo-50 text-indigo-600 rounded-xl mx-auto flex items-center justify-center">
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
            </svg>
          </div>
          <h3 className="text-base font-bold text-slate-900">Select an Academic Year Transition</h3>
          <p className="text-sm text-slate-500 max-w-md mx-auto">
            Choose your source academic year and destination academic year in the setup card above to view class-by-class progress and process student promotions.
          </p>
        </div>
      )}

      {/* Modals */}
      <CreateAcademicYearModal
        isOpen={isCreateYearModalOpen}
        onClose={() => setIsCreateYearModalOpen(false)}
        onSuccess={handleCreateDestinationYear}
        sourceYear={selectedSourceYear}
      />

      <PromotionPreviewModal
        isOpen={isPreviewModalOpen}
        onClose={() => setIsPreviewModalOpen(false)}
        onConfirm={handleConfirmWholeSchool}
        summary={previewSummary}
        title="Confirm Whole-School Promotion"
        isConfirming={isConfirmingWholeSchool}
      />

      <RollNumberReshuffleModal
        isOpen={isReshuffleModalOpen}
        onClose={() => setIsReshuffleModalOpen(false)}
        academicClass={reshuffleClass}
        sections={reshuffleSections}
        destinationYearId={activeTransition?.destination_academic_year}
        onSuccess={(res) => {
          setSuccessMsg(`Roll numbers successfully reshuffled for ${res.total_students} students!`)
        }}
      />

      <GraduateClassModal
        isOpen={!!graduationClassRecord}
        onClose={() => setGraduationClassRecord(null)}
        cls={graduationClassRecord}
        transition={activeTransition}
        onSuccess={(res) => {
          setSuccessMsg(`Successfully graduated ${res.graduated_count} students to Alumni cohort '${res.batch_name}'!`)
          if (activeTransition) {
            loadTransitionDetails(activeTransition.id, activeTransition.destination_academic_year)
          }
        }}
      />
    </div>
  )
}
