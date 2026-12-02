import { useState, useMemo } from 'react'
import { useAuth } from '../../auth/context/AuthContext'
import TimetableBuilderTab from '../components/TimetableBuilderTab'
import PeriodStructuresTab from '../components/PeriodStructuresTab'
import TeacherScheduleTab from '../components/TeacherScheduleTab'
import ParentScheduleTab from '../components/ParentScheduleTab'
import StudentScheduleTab from '../components/StudentScheduleTab'
import RoomsModal from '../components/RoomsModal'

export default function TimetablesPage() {
  const { user, roles, isSchoolAdmin } = useAuth()

  const isAdmin = useMemo(() => {
    return isSchoolAdmin || roles.includes('School Admin') || roles.includes('Admin') || user?.is_superuser
  }, [isSchoolAdmin, roles, user])

  const isTeacher = useMemo(() => {
    return roles.includes('Teacher') || Boolean(user?.staff_profile)
  }, [roles, user])

  const isAlumni = Boolean(user?.is_alumni) || roles.includes('Alumni')
  const isParent = !isAlumni && Boolean(user?.is_guardian || user?.guardian_profile || roles.some((r) => ['Guardian', 'Parent'].includes(r)))
  const isStudent = !isAlumni && Boolean(user?.is_student || roles.includes('Student'))

  const tabs = useMemo(() => {
    const list = []
    if (isAdmin) {
      list.push({ id: 'builder', name: 'Class Timetable Builder' })
      list.push({ id: 'periods', name: 'Period Structures' })
    }
    if ((isTeacher || isAdmin) && !isStudent) {
      list.push({ id: 'my_schedule', name: 'My Teaching Schedule' })
    }
    if (isParent) {
      list.push({ id: 'parent', name: 'Children Schedules' })
    }
    if (isStudent) {
      list.push({ id: 'student', name: 'My Class Timetable' })
    }
    return list
  }, [isAdmin, isTeacher, isParent, isStudent])

  // Default active tab based on primary role
  const defaultTab = useMemo(() => {
    if (isStudent) return 'student'
    if (isAdmin) return 'builder'
    if (isTeacher) return 'my_schedule'
    if (isParent) return 'parent'
    return 'student'
  }, [isAdmin, isTeacher, isParent, isStudent])

  const [activeTab, setActiveTab] = useState(defaultTab)
  const [isRoomsModalOpen, setIsRoomsModalOpen] = useState(false)

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Timetable Management</h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            Weekly period-based class schedules, period structures, room allocations, and conflict verification.
          </p>
        </div>

        {isAdmin && (
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setIsRoomsModalOpen(true)}
              className="px-4 py-2 text-sm font-semibold text-foreground bg-background border border-border hover:bg-muted/50 rounded-lg shadow-xs transition inline-flex items-center gap-2 cursor-pointer"
            >
              <svg className="w-4 h-4 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
              </svg>
              Rooms & Labs
            </button>
          </div>
        )}
      </div>

      {/* Tabs Navigation */}
      <div className="flex border-b border-border gap-6 overflow-x-auto">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`pb-3 text-sm font-semibold border-b-2 transition-colors cursor-pointer whitespace-nowrap ${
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
        {activeTab === 'builder' && <TimetableBuilderTab />}
        {activeTab === 'periods' && <PeriodStructuresTab />}
        {activeTab === 'my_schedule' && <TeacherScheduleTab />}
        {activeTab === 'parent' && <ParentScheduleTab />}
        {activeTab === 'student' && <StudentScheduleTab />}
      </div>

      {/* Rooms Modal */}
      {isRoomsModalOpen && (
        <RoomsModal
          isOpen={isRoomsModalOpen}
          onClose={() => setIsRoomsModalOpen(false)}
        />
      )}
    </div>
  )
}
