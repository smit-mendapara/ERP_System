import { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../../auth/context/AuthContext'
import StudentAttendanceTab from '../components/StudentAttendanceTab'
import StaffAttendanceTab from '../components/StaffAttendanceTab'
import StudentReportsTab from '../components/StudentReportsTab'
import StaffReportsTab from '../components/StaffReportsTab'

export default function AttendancePage() {
  const { user, roles, logout } = useAuth()
  const isSchoolAdmin = useMemo(() => {
    return roles.includes('School Admin') || roles.includes('Admin')
  }, [roles])
  const isPrincipal = roles.includes('Principal')
  const isTeacher = roles.includes('Teacher')
  const isClassTeacher = Boolean(user?.is_class_teacher)

  const [activeTab, setActiveTab] = useState('student_attendance')

  if (isTeacher && !isClassTeacher && !isSchoolAdmin && !isPrincipal) {
    return (
      <div className="max-w-xl mx-auto mt-12 p-8 bg-background border border-border rounded-2xl shadow-sm text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-amber-500/10 text-amber-600 flex items-center justify-center mx-auto text-xl font-bold">
          ⚠️
        </div>
        <h2 className="text-lg font-bold text-foreground">Access Restricted</h2>
        <p className="text-xs text-muted-foreground leading-relaxed">
          Attendance management is restricted to assigned Class Teachers and School Administrators. As a subject teacher, you do not have permission to view or record attendance rosters.
        </p>
        <div className="pt-2 flex items-center justify-center gap-3">
          <Link to="/" className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-xl hover:bg-primary/90">
            Back to Dashboard
          </Link>
          <button
            onClick={logout}
            className="px-4 py-2 text-xs font-semibold text-destructive hover:bg-destructive/10 border border-destructive/20 rounded-xl"
          >
            Logout
          </button>
        </div>
      </div>
    )
  }

  const tabs = [
    { id: 'student_attendance', name: 'Student Attendance' },
    ...(isSchoolAdmin ? [{ id: 'staff_attendance', name: 'Staff Attendance' }] : []),
    { id: 'student_reports', name: 'Student Reports' },
    ...(isSchoolAdmin ? [{ id: 'staff_reports', name: 'Staff Reports' }] : []),
  ]

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Attendance Management</h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            Record and review daily attendance rosters, track historical reports, and monitor school-wide trends.
          </p>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex border-b border-border gap-6">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`pb-3 text-sm font-semibold border-b-2 transition-colors cursor-pointer ${
                isActive
                  ? 'border-primary text-primary'
                  : 'border-transparent text-muted-foreground hover:text-foreground'
              }`}
            >
              {tab.name}
            </button>
          )
        })}
      </div>

      {/* Tab Panels */}
      <div>
        {activeTab === 'student_attendance' && <StudentAttendanceTab />}
        {activeTab === 'staff_attendance' && isSchoolAdmin && <StaffAttendanceTab />}
        {activeTab === 'student_reports' && <StudentReportsTab />}
        {activeTab === 'staff_reports' && isSchoolAdmin && <StaffReportsTab />}
      </div>
    </div>
  )
}

