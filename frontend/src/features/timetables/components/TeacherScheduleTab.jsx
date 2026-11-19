import { useState, useEffect } from 'react'
import { timetablesApi } from '../api/timetablesApi'
import TimetableGrid from './TimetableGrid'

export default function TeacherScheduleTab() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState(null)

  useEffect(() => {
    loadSchedule()
  }, [])

  const loadSchedule = async () => {
    setLoading(true)
    setErrorMessage(null)
    try {
      const res = await timetablesApi.getMySchedule()
      setData(res.data || res)
    } catch (err) {
      setErrorMessage(err.response?.data?.error || 'Failed to load teaching schedule.')
    } finally {
      setLoading(false)
    }
  }

  // Group entries by period to construct period list if needed
  const periodMap = new Map()
  if (data?.entries) {
    data.entries.forEach((e) => {
      if (e.period_details && !periodMap.has(e.period_details.id)) {
        periodMap.set(e.period_details.id, {
          id: e.period_details.id,
          name: e.period_details.name,
          period_number: e.period_details.period_number,
          period_type: e.period_details.period_type,
          start_time: e.period_details.start_time,
          end_time: e.period_details.end_time,
        })
      }
    })
  }
  const periods = Array.from(periodMap.values()).sort((a, b) => a.period_number - b.period_number)

  return (
    <div className="space-y-6">
      {/* Header bar */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-semibold text-slate-900">
            {data?.teacher ? `${data.teacher.full_name}'s Teaching Schedule` : 'Teaching Schedule'}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Academic Year: <strong className="text-slate-800">{data?.academic_year?.name || 'Active Year'}</strong>
          </p>
        </div>

        <button
          type="button"
          onClick={() => window.print()}
          className="px-3.5 py-2 text-xs font-semibold text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-lg shadow-xs transition flex items-center gap-1.5 cursor-pointer"
        >
          <svg className="w-4 h-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
          </svg>
          Print Schedule
        </button>
      </div>

      {errorMessage && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs font-semibold text-red-800">
          {errorMessage}
        </div>
      )}

      {loading ? (
        <div className="p-16 text-center text-slate-500 bg-white rounded-xl border border-slate-200">
          <svg className="animate-spin w-8 h-8 text-indigo-600 mx-auto mb-3" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
          </svg>
          <p className="text-sm font-medium">Loading schedule...</p>
        </div>
      ) : data?.entries?.length > 0 ? (
        <TimetableGrid
          periods={periods}
          workingDays={data.working_days || []}
          entries={data.entries}
          readOnly={true}
          title={`Teacher: ${data.teacher?.full_name}`}
          subtitle={`Assigned Teaching Slots: ${data.entries.length}`}
        />
      ) : (
        <div className="p-16 text-center text-slate-400 bg-white rounded-xl border border-dashed border-slate-200">
          <p className="text-sm font-semibold text-slate-600">No Teaching Assignments Scheduled</p>
          <p className="text-xs text-slate-400 mt-1">You do not currently have any scheduled teaching slots in the active academic year.</p>
        </div>
      )}
    </div>
  )
}
