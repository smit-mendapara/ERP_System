import { useState, useEffect } from 'react'
import { timetablesApi } from '../api/timetablesApi'
import TimetableGrid from './TimetableGrid'

export default function ParentScheduleTab() {
  const [children, setChildren] = useState([])
  const [selectedStudentId, setSelectedStudentId] = useState('')
  const [scheduleData, setScheduleData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState(null)

  useEffect(() => {
    loadChildren()
  }, [])

  const loadChildren = async () => {
    setLoading(true)
    try {
      const res = await timetablesApi.getParentChildren()
      const list = res.data?.children || res.children || []
      setChildren(list)
      if (list.length > 0) {
        setSelectedStudentId(list[0].student_id)
      }
    } catch (err) {
      setErrorMessage(err.response?.data?.error || 'Failed to load children.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!selectedStudentId) return
    loadChildSchedule(selectedStudentId)
  }, [selectedStudentId])

  const loadChildSchedule = async (studentId) => {
    setLoading(true)
    setErrorMessage(null)
    try {
      const res = await timetablesApi.getChildSchedule(studentId)
      setScheduleData(res.data || res)
    } catch (err) {
      setErrorMessage(err.response?.data?.error || 'Failed to load child timetable.')
    } finally {
      setLoading(false)
    }
  }

  const selectedChild = children.find((c) => c.student_id === selectedStudentId)

  return (
    <div className="space-y-6">
      {/* Top Bar with Child Selector */}
      <div className="bg-background p-5 rounded-xl border border-border shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Select Child:
          </label>
          <div className="flex flex-wrap gap-2">
            {children.map((child) => (
              <button
                key={child.student_id}
                type="button"
                onClick={() => setSelectedStudentId(child.student_id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  selectedStudentId === child.student_id
                    ? 'bg-primary text-white shadow-xs'
                    : 'bg-muted text-foreground hover:bg-muted'
                }`}
              >
                {child.full_name} ({child.current_class || 'Enrolled'} - {child.current_section || ''})
              </button>
            ))}
          </div>
        </div>

        <button
          type="button"
          onClick={() => window.print()}
          className="px-3.5 py-2 text-xs font-semibold text-foreground bg-background border border-border hover:bg-muted/50 rounded-lg shadow-xs transition flex items-center gap-1.5 cursor-pointer"
        >
          <svg className="w-4 h-4 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
          </svg>
          Print Schedule
        </button>
      </div>

      {errorMessage && (
        <div className="p-4 bg-destructive/10 border border-destructive/30 rounded-xl text-xs font-semibold text-red-800">
          {errorMessage}
        </div>
      )}

      {loading ? (
        <div className="p-16 text-center text-muted-foreground bg-background rounded-xl border border-border">
          <svg className="animate-spin w-8 h-8 text-primary mx-auto mb-3" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
          </svg>
          <p className="text-sm font-medium">Loading schedule...</p>
        </div>
      ) : scheduleData?.periods?.length > 0 ? (
        <TimetableGrid
          periods={scheduleData.periods || []}
          workingDays={scheduleData.working_days || []}
          entries={scheduleData.entries || []}
          readOnly={true}
          title={`${scheduleData.student?.full_name} (${scheduleData.section?.class_name} - ${scheduleData.section?.name})`}
          subtitle={`Academic Year: ${scheduleData.section?.year_name || 'Current Session'}`}
        />
      ) : (
        <div className="p-16 text-center text-muted-foreground bg-background rounded-xl border border-dashed border-border">
          <p className="text-sm font-semibold text-muted-foreground">No Timetable Scheduled</p>
          <p className="text-xs text-muted-foreground mt-1">There is no active timetable published for this student's class and section.</p>
        </div>
      )}
    </div>
  )
}
