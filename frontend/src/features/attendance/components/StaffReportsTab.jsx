import { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import attendanceApi from '../api/attendanceApi'
import staffApi from '../../staff/api/staffApi'
import Button from '../../../components/ui/Button'

export default function StaffReportsTab() {
  const todayStr = useMemo(() => new Date().toISOString().split('T')[0], [])
  const monthAgoStr = useMemo(() => {
    const d = new Date()
    d.setDate(d.getDate() - 30)
    return d.toISOString().split('T')[0]
  }, [])

  const [selectedDepartmentId, setSelectedDepartmentId] = useState('')
  const [startDate, setStartDate] = useState(monthAgoStr)
  const [endDate, setEndDate] = useState(todayStr)
  const [searchTerm, setSearchTerm] = useState('')

  // 1. Fetch Departments
  const { data: departmentsResponse } = useQuery({
    queryKey: ['staff-departments'],
    queryFn: () => staffApi.getDepartments(),
  })
  const departments = departmentsResponse?.results || departmentsResponse || []

  // 2. Fetch Staff History Report
  const {
    data: staffReport = [],
    isLoading: isReportLoading,
  } = useQuery({
    queryKey: ['staff-attendance-report', selectedDepartmentId, startDate, endDate],
    queryFn: () =>
      attendanceApi.getStaffReport({
        department_id: selectedDepartmentId,
        start_date: startDate,
        end_date: endDate,
      }),
  })

  // 3. Fetch Daily Summary for endDate
  const {
    data: dailySummary,
    isLoading: isSummaryLoading,
  } = useQuery({
    queryKey: ['staff-attendance-summary', selectedDepartmentId, endDate],
    queryFn: () =>
      attendanceApi.getStaffSummary({
        date: endDate,
        department: selectedDepartmentId,
      }),
  })

  // Filter staff by search term
  const filteredStaff = useMemo(() => {
    if (!searchTerm.trim()) return staffReport
    const q = searchTerm.toLowerCase()
    return staffReport.filter(
      (s) =>
        s.full_name.toLowerCase().includes(q) ||
        s.employee_id.toLowerCase().includes(q)
    )
  }, [staffReport, searchTerm])

  // CSV Export handler
  const handleExportCsv = async () => {
    try {
      const blob = await attendanceApi.exportStaffCsv({
        department_id: selectedDepartmentId,
        start_date: startDate,
        end_date: endDate,
      })
      const url = window.URL.createObjectURL(new Blob([blob]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `staff_attendance_report_${startDate}_to_${endDate}.csv`)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (e) {
      alert('Failed to export CSV: ' + (e.message || 'Network error'))
    }
  }

  return (
    <div className="space-y-6">
      {/* Controls Card */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <h3 className="text-base font-semibold text-slate-800">Staff Attendance Analytics & Reports</h3>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={handleExportCsv}
            disabled={isReportLoading || staffReport.length === 0}
          >
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Export CSV
          </Button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
              Department
            </label>
            <select
              value={selectedDepartmentId}
              onChange={(e) => setSelectedDepartmentId(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800"
            >
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
              Start Date
            </label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
              End Date
            </label>
            <input
              type="date"
              max={todayStr}
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 p-2.5 bg-white text-slate-800"
            />
          </div>
        </div>
      </div>

      {/* Summary Metrics on endDate */}
      {dailySummary && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-xs font-medium text-slate-500 block">Total Active</span>
            <span className="text-xl font-bold text-slate-900 mt-1 block">{dailySummary.total_active_staff}</span>
          </div>

          <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-xs font-medium text-slate-500 block">Present on {endDate}</span>
            <span className="text-xl font-bold text-emerald-600 mt-1 block">{dailySummary.present_count}</span>
          </div>

          <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-xs font-medium text-slate-500 block">Absent</span>
            <span className="text-xl font-bold text-rose-600 mt-1 block">{dailySummary.absent_count}</span>
          </div>

          <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-xs font-medium text-slate-500 block">Half Day</span>
            <span className="text-xl font-bold text-amber-600 mt-1 block">{dailySummary.half_day_count}</span>
          </div>

          <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-xs font-medium text-slate-500 block">On Leave</span>
            <span className="text-xl font-bold text-blue-600 mt-1 block">{dailySummary.on_leave_count}</span>
          </div>

          <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-xs">
            <span className="text-xs font-medium text-slate-500 block">Attendance %</span>
            <span className="text-xl font-bold text-indigo-600 mt-1 block">
              {dailySummary.attendance_percentage !== null ? `${dailySummary.attendance_percentage}%` : 'N/A'}
            </span>
          </div>
        </div>
      )}

      {/* Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex items-center justify-between">
          <div className="relative w-full max-w-xs">
            <input
              type="text"
              placeholder="Search by staff name or ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full text-xs rounded-lg border border-slate-300 p-2 pl-8 bg-slate-50 text-slate-800 focus:bg-white focus:outline-hidden"
            />
            <svg className="w-4 h-4 text-slate-400 absolute left-2.5 top-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
          <span className="text-xs text-slate-500">
            Shows recorded attendance between {startDate} and {endDate}.
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-700">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase tracking-wider text-slate-500">
              <tr>
                <th className="py-3 px-4">Emp ID</th>
                <th className="py-3 px-4">Staff Member</th>
                <th className="py-3 px-4">Department</th>
                <th className="py-3 px-4 text-center">Recorded Days</th>
                <th className="py-3 px-4 text-center text-emerald-700">Present</th>
                <th className="py-3 px-4 text-center text-rose-700">Absent</th>
                <th className="py-3 px-4 text-center text-amber-700">Half Day</th>
                <th className="py-3 px-4 text-center text-blue-700">On Leave</th>
                <th className="py-3 px-4 text-center">Effective %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isReportLoading ? (
                <tr>
                  <td colSpan="9" className="text-center py-8 text-slate-500">Loading staff history report...</td>
                </tr>
              ) : filteredStaff.length === 0 ? (
                <tr>
                  <td colSpan="9" className="text-center py-8 text-slate-500">No attendance records found for this period.</td>
                </tr>
              ) : (
                filteredStaff.map((s) => {
                  const pct = s.attendance_percentage
                  let badgeClass = 'bg-slate-100 text-slate-600'
                  if (pct !== null) {
                    if (pct >= 85) badgeClass = 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    else if (pct >= 70) badgeClass = 'bg-amber-50 text-amber-700 border border-amber-200'
                    else badgeClass = 'bg-rose-50 text-rose-700 border border-rose-200'
                  }

                  return (
                    <tr key={s.staff_id} className="hover:bg-slate-50/50">
                      <td className="py-3 px-4 font-mono text-xs text-slate-600">{s.employee_id}</td>
                      <td className="py-3 px-4">
                        <span className="font-medium text-slate-900">{s.full_name}</span>
                        <span className="block text-xs text-slate-400">{s.designation_name}</span>
                      </td>
                      <td className="py-3 px-4 text-xs text-slate-600">{s.department_name || '—'}</td>
                      <td className="py-3 px-4 text-center font-mono text-xs">{s.total_recorded_days}</td>
                      <td className="py-3 px-4 text-center font-mono text-xs text-emerald-700 font-semibold">{s.present_count}</td>
                      <td className="py-3 px-4 text-center font-mono text-xs text-rose-700 font-semibold">{s.absent_count}</td>
                      <td className="py-3 px-4 text-center font-mono text-xs text-amber-700 font-semibold">{s.half_day_count}</td>
                      <td className="py-3 px-4 text-center font-mono text-xs text-blue-700 font-semibold">{s.on_leave_count}</td>
                      <td className="py-3 px-4 text-center">
                        <span className={`inline-block px-2.5 py-1 rounded-full text-xs font-semibold ${badgeClass}`}>
                          {pct !== null ? `${pct}%` : 'N/A'}
                        </span>
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

