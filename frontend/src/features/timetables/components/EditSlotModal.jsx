import { useState, useEffect } from 'react'

import AppSelect from '@/components/ui/AppSelect'
export default function EditSlotModal({
  isOpen,
  onClose,
  slotData, // { day_of_week, period, existingEntry }
  curriculumAssignments = [],
  rooms = [],
  onSave,
  onClear,
}) {
  const [subjectId, setSubjectId] = useState('')
  const [teacherId, setTeacherId] = useState('')
  const [roomId, setRoomId] = useState('')
  const [remarks, setRemarks] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (slotData?.existingEntry) {
      const e = slotData.existingEntry
      setSubjectId(e.subject || e.subject_details?.id || '')
      setTeacherId(e.teacher || e.teacher_details?.id || '')
      setRoomId(e.room || e.room_details?.id || '')
      setRemarks(e.remarks || '')
    } else {
      setSubjectId('')
      setTeacherId('')
      setRoomId('')
      setRemarks('')
    }
    setError('')
  }, [slotData])

  if (!isOpen || !slotData) return null

  // Filter distinct subjects from curriculum assignments
  const subjectMap = new Map()
  curriculumAssignments.forEach((a) => {
    if (!subjectMap.has(a.subject_id)) {
      subjectMap.set(a.subject_id, {
        id: a.subject_id,
        name: a.subject_name,
        code: a.subject_code,
      })
    }
  })
  const availableSubjects = Array.from(subjectMap.values())

  // Teachers available for the selected subject
  const availableTeachers = curriculumAssignments
    .filter((a) => a.subject_id === subjectId)
    .map((a) => ({
      id: a.teacher_id,
      name: a.teacher_name,
    }))

  const handleSubjectChange = (e) => {
    const sId = e.target.value
    setSubjectId(sId)
    // Auto-select teacher if only one teaches this subject in this section
    const teachers = curriculumAssignments.filter((a) => a.subject_id === sId)
    if (teachers.length === 1) {
      setTeacherId(teachers[0].teacher_id)
    } else {
      setTeacherId('')
    }
  }

  const handleSave = (e) => {
    e.preventDefault()
    if (!subjectId) {
      setError('Please select a subject.')
      return
    }
    if (!teacherId) {
      setError('Please select an authorized teacher.')
      return
    }

    onSave({
      day_of_week: slotData.day_of_week,
      period_id: slotData.period.id,
      subject_id: subjectId,
      teacher_id: teacherId,
      room_id: roomId || null,
      remarks: remarks.trim(),
    })
    onClose()
  }

  const handleClear = () => {
    onClear({
      day_of_week: slotData.day_of_week,
      period_id: slotData.period.id,
    })
    onClose()
  }

  const dayNames = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
  const dayName = dayNames[slotData.day_of_week] || 'Day'

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4 overflow-y-auto">
      <div className="bg-background rounded-xl shadow-xl border border-border max-w-lg w-full overflow-hidden">
        <div className="px-6 py-4 border-b border-border flex items-center justify-between bg-muted/50">
          <div>
            <h3 className="text-lg font-bold text-foreground">
              Schedule Slot: {dayName}
            </h3>
            <p className="text-xs text-muted-foreground mt-0.5">
              {slotData.period.name} ({slotData.period.start_time} - {slotData.period.end_time})
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-muted-foreground hover:text-muted-foreground p-1.5 rounded-lg hover:bg-muted/50 transition cursor-pointer"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSave} className="p-6 space-y-4">
          {error && (
            <div className="p-3 bg-destructive/10 border border-destructive/30 rounded-lg text-xs font-semibold text-destructive">
              {error}
            </div>
          )}

          {/* Subject Dropdown */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Subject <span className="text-destructive">*</span>
            </label>
            {availableSubjects.length === 0 ? (
              <div className="text-xs text-amber-700 bg-amber-50 p-2.5 rounded-lg border border-amber-200">
                No subjects assigned to this section yet. Assign subjects and teachers first in Staff / Academic Teacher Assignments.
              </div>
            ) : (
              <AppSelect
                value={subjectId}
                onChange={handleSubjectChange}
                required
                className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
              >
                <option value="">-- Select Subject --</option>
                {availableSubjects.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.code} - {s.name}
                  </option>
                ))}
              </AppSelect>
            )}
          </div>

          {/* Teacher Dropdown */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Teacher <span className="text-destructive">*</span>
            </label>
            <AppSelect
              value={teacherId}
              onChange={(e) => setTeacherId(e.target.value)}
              disabled={!subjectId}
              required
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden disabled:bg-muted disabled:text-muted-foreground"
            >
              <option value="">
                {subjectId ? '-- Select Authorized Teacher --' : '-- Choose a subject first --'}
              </option>
              {availableTeachers.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Room Allocation */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Room / Classroom (Optional)
            </label>
            <AppSelect
              value={roomId}
              onChange={(e) => setRoomId(e.target.value)}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            >
              <option value="">-- Default Section Room / None --</option>
              {rooms.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name} {r.capacity ? `(Capacity: ${r.capacity})` : ''}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Remarks */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Remarks (Optional)
            </label>
            <input
              type="text"
              placeholder="e.g. Lab Session, Bring Geometry Box"
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              maxLength={255}
              className="w-full text-sm rounded-lg border border-border p-2.5 bg-background text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            />
          </div>

          {/* Action Buttons */}
          <div className="pt-3 border-t border-border flex items-center justify-between gap-3">
            {slotData.existingEntry ? (
              <button
                type="button"
                onClick={handleClear}
                className="px-4 py-2 text-sm font-semibold text-destructive hover:text-destructive bg-destructive/10 hover:bg-red-100 rounded-lg transition cursor-pointer"
              >
                Clear Slot
              </button>
            ) : (
              <div />
            )}
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 text-sm font-semibold text-muted-foreground hover:text-foreground bg-muted hover:bg-muted rounded-lg transition cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={!subjectId || !teacherId}
                className="px-4 py-2 text-sm font-semibold text-white bg-primary hover:bg-primary/90 disabled:opacity-50 rounded-lg shadow-xs transition cursor-pointer"
              >
                Save Slot
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  )
}
