import { useState, useEffect } from 'react'
import { timetablesApi } from '../api/timetablesApi'
import TimetableGrid from './TimetableGrid'
import EditSlotModal from './EditSlotModal'
import CopyTimetableModal from './CopyTimetableModal'

export default function TimetableBuilderTab() {
  const [academicYears, setAcademicYears] = useState([])
  const [selectedYearId, setSelectedYearId] = useState('')
  const [classes, setClasses] = useState([])
  const [selectedClassId, setSelectedClassId] = useState('')
  const [sections, setSections] = useState([])
  const [selectedSectionId, setSelectedSectionId] = useState('')

  // Period structures for current academic year & chosen structure
  const [periodStructures, setPeriodStructures] = useState([])
  const [selectedStructureId, setSelectedStructureId] = useState('')

  const [scheduleData, setScheduleData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [statusMessage, setStatusMessage] = useState(null)
  const [errorMessage, setErrorMessage] = useState(null)

  // Local entries cache for editing
  const [pendingEntries, setPendingEntries] = useState([])
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false)

  // Modals
  const [activeSlotData, setActiveSlotData] = useState(null)
  const [isCopyModalOpen, setIsCopyModalOpen] = useState(false)

  // Initial load: academic years
  useEffect(() => {
    loadAcademicYears()
  }, [])

  const loadAcademicYears = async () => {
    try {
      const res = await timetablesApi.getAcademicYears()
      const years = Array.isArray(res) ? res : (res?.data?.results || res?.data || [])
      setAcademicYears(years)
      const active = years.find((y) => y.is_active) || years[0]
      if (active) setSelectedYearId(active.id)
    } catch (err) {
      console.error('Failed to load academic years:', err)
    }
  }

  // When selectedYearId changes, load classes and period structures
  useEffect(() => {
    if (!selectedYearId) {
      setClasses([])
      setSelectedClassId('')
      setPeriodStructures([])
      setSelectedStructureId('')
      return
    }
    loadClasses(selectedYearId)
    loadPeriodStructures(selectedYearId)
  }, [selectedYearId])

  const loadClasses = async (yearId) => {
    try {
      const res = await timetablesApi.getAcademicClasses(yearId)
      const classList = Array.isArray(res) ? res : (res?.data?.results || res?.data || [])
      setClasses(classList)
      if (classList.length > 0) {
        setSelectedClassId(classList[0].id)
      } else {
        setSelectedClassId('')
      }
    } catch (err) {
      console.error('Failed to load classes:', err)
    }
  }

  const loadPeriodStructures = async (yearId) => {
    try {
      const res = await timetablesApi.getPeriodStructures({ academic_year: yearId })
      const list = Array.isArray(res) ? res : (res?.data?.results || res?.data || [])
      setPeriodStructures(list)
    } catch (err) {
      console.error('Failed to load period structures:', err)
    }
  }

  // When selectedClassId changes, load sections
  useEffect(() => {
    if (!selectedClassId) {
      setSections([])
      setSelectedSectionId('')
      return
    }
    loadSections(selectedClassId)
  }, [selectedClassId])

  const loadSections = async (classId) => {
    try {
      const res = await timetablesApi.getSections(classId)
      const secList = Array.isArray(res) ? res : (res?.data?.results || res?.data || [])
      setSections(secList)
      if (secList.length > 0) {
        setSelectedSectionId(secList[0].id)
      } else {
        setSelectedSectionId('')
      }
    } catch (err) {
      console.error('Failed to load sections:', err)
    }
  }

  // When selectedSectionId changes, load section schedule
  useEffect(() => {
    if (!selectedSectionId) {
      setScheduleData(null)
      setPendingEntries([])
      setHasUnsavedChanges(false)
      setSelectedStructureId('')
      return
    }
    loadSectionSchedule(selectedSectionId)
  }, [selectedSectionId])

  const loadSectionSchedule = async (sectionId, structureId = null) => {
    setLoading(true)
    setErrorMessage(null)
    setStatusMessage(null)
    try {
      const res = await timetablesApi.getSectionSchedule(sectionId, structureId)
      const data = res.data || res
      setScheduleData(data)
      setPendingEntries(data.entries || [])
      setHasUnsavedChanges(false)

      if (structureId) {
        setSelectedStructureId(structureId)
      } else if (data.period_structure) {
        setSelectedStructureId(data.period_structure.id)
      } else {
        setSelectedStructureId('')
      }

      if (data.available_period_structures && data.available_period_structures.length > 0) {
        setPeriodStructures(data.available_period_structures)
      }
    } catch (err) {
      const msg = err.response?.data?.error || 'Failed to load timetable for selected section.'
      setErrorMessage(typeof msg === 'object' ? JSON.stringify(msg) : msg)
      setScheduleData(null)
    } finally {
      setLoading(false)
    }
  }

  // Handle switching Period Structure from the dropdown
  const handleStructureChange = async (newStructureId) => {
    setSelectedStructureId(newStructureId)
    if (selectedSectionId) {
      await loadSectionSchedule(selectedSectionId, newStructureId || null)
      setHasUnsavedChanges(true)
    }
  }

  // Handle slot click from grid
  const handleSlotClick = (dayOfWeek, period, existingEntry) => {
    const pId = period.id
    const currentEntry = pendingEntries.find(
      (e) => e.day_of_week === dayOfWeek && ((e.period?.id || e.period) === pId)
    )

    setActiveSlotData({
      day_of_week: dayOfWeek,
      period,
      existingEntry: currentEntry || existingEntry,
    })
  }

  // Save slot to pendingEntries
  const handleSaveSlot = (slotItem) => {
    const updated = pendingEntries.filter(
      (e) => !(e.day_of_week === slotItem.day_of_week && ((e.period?.id || e.period) === slotItem.period_id))
    )

    const sObj = scheduleData?.curriculum_assignments?.find((a) => a.subject_id === slotItem.subject_id)
    const tObj = scheduleData?.curriculum_assignments?.find((a) => a.teacher_id === slotItem.teacher_id)
    const rObj = scheduleData?.rooms?.find((r) => r.id === slotItem.room_id)

    updated.push({
      day_of_week: slotItem.day_of_week,
      period: slotItem.period_id,
      subject: slotItem.subject_id,
      teacher: slotItem.teacher_id,
      room: slotItem.room_id,
      remarks: slotItem.remarks,
      subject_details: sObj ? { id: sObj.subject_id, name: sObj.subject_name, code: sObj.subject_code } : null,
      teacher_details: tObj ? { id: tObj.teacher_id, full_name: tObj.teacher_name } : null,
      room_details: rObj ? { id: rObj.id, name: rObj.name, capacity: rObj.capacity } : null,
    })

    setPendingEntries(updated)
    setHasUnsavedChanges(true)
  }

  // Clear slot from pendingEntries
  const handleClearSlot = ({ day_of_week, period_id }) => {
    const updated = pendingEntries.filter(
      (e) => !(e.day_of_week === day_of_week && ((e.period?.id || e.period) === period_id))
    )
    setPendingEntries(updated)
    setHasUnsavedChanges(true)
  }

  // Save changes to backend
  const handleSaveTimetable = async () => {
    if (!selectedSectionId) return
    setSaving(true)
    setErrorMessage(null)
    setStatusMessage(null)

    const entriesPayload = pendingEntries.map((e) => ({
      day_of_week: e.day_of_week,
      period_id: e.period?.id || e.period,
      subject_id: e.subject?.id || e.subject,
      teacher_id: e.teacher?.id || e.teacher,
      room_id: e.room?.id || e.room || null,
      remarks: e.remarks || '',
    }))

    try {
      const res = await timetablesApi.bulkSaveTimetable({
        section_id: selectedSectionId,
        period_structure_id: selectedStructureId || null,
        entries: entriesPayload,
      })
      setStatusMessage(res.data?.message || 'Timetable saved successfully.')
      setHasUnsavedChanges(false)
      await loadSectionSchedule(selectedSectionId, selectedStructureId || null)
    } catch (err) {
      const errObj = err.response?.data?.error
      if (typeof errObj === 'object') {
        const errorList = Object.entries(errObj).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`)
        setErrorMessage(errorList.join(' | '))
      } else {
        setErrorMessage(errObj || 'Failed to save timetable changes.')
      }
    } finally {
      setSaving(false)
    }
  }

  const handlePrint = () => {
    window.print()
  }

  return (
    <div className="space-y-6">
      {/* Selector Control Panel */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs print:hidden">
        <h3 className="text-base font-semibold text-slate-800 mb-4">Select Timetable Context</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* 1. Academic Year */}
          <div>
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

          {/* 2. Academic Class */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
              Class / Grade
            </label>
            <select
              value={selectedClassId}
              onChange={(e) => setSelectedClassId(e.target.value)}
              disabled={classes.length === 0}
              className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden disabled:bg-slate-100"
            >
              {classes.length === 0 && <option value="">No classes configured</option>}
              {classes.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.class_grade_name || c.name || `Class ${c.display_order || ''}`}
                </option>
              ))}
            </select>
          </div>

          {/* 3. Section */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
              Section
            </label>
            <select
              value={selectedSectionId}
              onChange={(e) => setSelectedSectionId(e.target.value)}
              disabled={sections.length === 0}
              className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden disabled:bg-slate-100"
            >
              {sections.length === 0 && <option value="">No sections found</option>}
              {sections.map((s) => (
                <option key={s.id} value={s.id}>
                  Section {s.name}
                </option>
              ))}
            </select>
          </div>

          {/* 4. Period Structure Dropdown */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
              Period Structure
            </label>
            <select
              value={selectedStructureId}
              onChange={(e) => handleStructureChange(e.target.value)}
              disabled={periodStructures.length === 0}
              className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden disabled:bg-slate-100"
            >
              {periodStructures.length === 0 ? (
                <option value="">No structures found for year</option>
              ) : (
                <>
                  <option value="">-- Choose Period Structure --</option>
                  {periodStructures.map((ps) => (
                    <option key={ps.id} value={ps.id}>
                      {ps.name} {ps.is_default ? '(Default)' : ''}
                    </option>
                  ))}
                </>
              )}
            </select>
          </div>
        </div>

        {/* Action Toolbar */}
        {scheduleData && (
          <div className="mt-5 pt-4 border-t border-slate-200 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500">
                Active Structure: <strong className="text-slate-800">{scheduleData.period_structure?.name || 'None Assigned'}</strong>
              </span>
              {hasUnsavedChanges && (
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-700 bg-amber-50 border border-amber-200 px-2.5 py-1 rounded-full">
                  <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
                  Unsaved changes
                </span>
              )}
            </div>

            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={() => setIsCopyModalOpen(true)}
                className="px-3.5 py-2 text-xs font-semibold text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-lg shadow-xs transition flex items-center gap-1.5 cursor-pointer"
              >
                <svg className="w-4 h-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
                Copy Timetable
              </button>

              <button
                type="button"
                onClick={handlePrint}
                className="px-3.5 py-2 text-xs font-semibold text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-lg shadow-xs transition flex items-center gap-1.5 cursor-pointer"
              >
                <svg className="w-4 h-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
                </svg>
                Print Schedule
              </button>

              <button
                type="button"
                onClick={handleSaveTimetable}
                disabled={!hasUnsavedChanges || saving}
                className="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 rounded-lg shadow-xs transition flex items-center gap-1.5 cursor-pointer"
              >
                {saving ? (
                  <>
                    <svg className="animate-spin w-3.5 h-3.5 text-white" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
                    </svg>
                    Saving...
                  </>
                ) : (
                  'Save Timetable'
                )}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Alert Messages */}
      {statusMessage && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-xs font-semibold text-emerald-800 flex items-center justify-between">
          <span>{statusMessage}</span>
          <button onClick={() => setStatusMessage(null)} className="text-emerald-600 hover:text-emerald-900 font-bold ml-2 cursor-pointer">✕</button>
        </div>
      )}
      {errorMessage && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs font-semibold text-red-800 flex items-center justify-between">
          <span>{errorMessage}</span>
          <button onClick={() => setErrorMessage(null)} className="text-red-600 hover:text-red-900 font-bold ml-2 cursor-pointer">✕</button>
        </div>
      )}

      {/* Grid Content */}
      {loading ? (
        <div className="p-16 text-center text-slate-500 bg-white rounded-xl border border-slate-200">
          <svg className="animate-spin w-8 h-8 text-indigo-600 mx-auto mb-3" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
          </svg>
          <p className="text-sm font-medium">Loading section schedule...</p>
        </div>
      ) : scheduleData ? (
        <div>
          {!scheduleData.period_structure ? (
            <div className="p-8 text-center bg-amber-50 border border-amber-200 rounded-xl text-amber-800 text-xs font-medium mb-4">
              No period structure is assigned to this class or set as default for this academic year. Please select a Period Structure in the dropdown above or create one in the Period Structures tab.
            </div>
          ) : null}
          <TimetableGrid
            periods={scheduleData.periods || []}
            workingDays={scheduleData.working_days || []}
            entries={pendingEntries}
            onSlotClick={handleSlotClick}
            readOnly={false}
            title={`${scheduleData.section?.class_name} - Section ${scheduleData.section?.name}`}
            subtitle={`Academic Year: ${scheduleData.section?.academic_year_name}`}
          />
        </div>
      ) : (
        <div className="p-16 text-center text-slate-400 bg-white rounded-xl border border-dashed border-slate-200">
          <svg className="w-12 h-12 mx-auto text-slate-300 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
          </svg>
          <p className="text-sm font-semibold text-slate-600">Select a Class and Section</p>
          <p className="text-xs text-slate-400 mt-1">Choose an academic year, class, section, and period structure above to view or build its timetable.</p>
        </div>
      )}

      {/* Edit Slot Modal */}
      {activeSlotData && (
        <EditSlotModal
          isOpen={Boolean(activeSlotData)}
          onClose={() => setActiveSlotData(null)}
          slotData={activeSlotData}
          curriculumAssignments={scheduleData?.curriculum_assignments || []}
          rooms={scheduleData?.rooms || []}
          onSave={handleSaveSlot}
          onClear={handleClearSlot}
        />
      )}

      {/* Copy Timetable Modal */}
      {isCopyModalOpen && (
        <CopyTimetableModal
          isOpen={isCopyModalOpen}
          onClose={() => setIsCopyModalOpen(false)}
          sourceSectionId={selectedSectionId}
          sourceSectionName={`${scheduleData?.section?.class_name} - Section ${scheduleData?.section?.name}`}
          academicYears={academicYears}
          onSuccess={() => {
            setIsCopyModalOpen(false)
            if (selectedSectionId) loadSectionSchedule(selectedSectionId, selectedStructureId || null)
          }}
        />
      )}
    </div>
  )
}
