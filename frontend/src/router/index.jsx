import { createBrowserRouter, Link } from 'react-router-dom'
import LoginPage from '../features/auth/pages/LoginPage'
import ProtectedRoute from '../components/layout/ProtectedRoute'
import AppShell from '../components/layout/AppShell'
import OverviewPage from '../features/dashboard/pages/OverviewPage'
import SchoolSettingsPage from '../features/school_settings/pages/SchoolSettingsPage'
import AcademicManagementPage from '../features/academics/pages/AcademicManagementPage'
import StudentListPage from '../features/students/pages/StudentListPage'
import StudentCreatePage from '../features/students/pages/StudentCreatePage'
import StudentDetailPage from '../features/students/pages/StudentDetailPage'
import StudentEditPage from '../features/students/pages/StudentEditPage'
import GuardianListPage from '../features/guardians/pages/GuardianListPage'
import GuardianDetailPage from '../features/guardians/pages/GuardianDetailPage'
import StaffListPage from '../features/staff/pages/StaffListPage'
import StaffCreatePage from '../features/staff/pages/StaffCreatePage'
import StaffDetailPage from '../features/staff/pages/StaffDetailPage'
import StaffEditPage from '../features/staff/pages/StaffEditPage'
import StaffInvitationAcceptPage from '../features/staff/pages/StaffInvitationAcceptPage'
import AttendancePage from '../features/attendance/pages/AttendancePage'
import HolidaysPage from '../features/holidays/pages/HolidaysPage'
import LeavesPage from '../features/leaves/pages/LeavesPage'
import TimetablesPage from '../features/timetables/pages/TimetablesPage'
import ActivityLogsPage from '../features/activityLogs/pages/ActivityLogsPage'

function NotFoundPage() {
  return (
    <div className="py-16 text-center space-y-4">
      <div className="h-16 w-16 bg-slate-100 text-slate-500 rounded-2xl mx-auto flex items-center justify-center font-bold text-xl border border-slate-200">
        404
      </div>
      <h2 className="text-2xl font-bold text-slate-900">Page Not Found</h2>
      <p className="text-sm text-slate-600 max-w-sm mx-auto">
        The requested resource or management view does not exist or has moved.
      </p>
      <div>
        <Link
          to="/"
          className="inline-block px-4 py-2 text-sm font-semibold text-white bg-indigo-600 rounded-xl hover:bg-indigo-700 shadow-xs transition"
        >
          Return to Overview
        </Link>
      </div>
    </div>
  )
}

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/staff-invite/:token',
    element: <StaffInvitationAcceptPage />,
  },
  {
    path: '/',
    element: (
      <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Teacher']}>
        <AppShell />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <OverviewPage />,
      },
      {
        path: 'settings',
        element: <SchoolSettingsPage />,
      },
      {
        path: 'academics',
        element: <AcademicManagementPage />,
      },
      {
        path: 'students',
        element: <StudentListPage />,
      },
      {
        path: 'students/new',
        element: <StudentCreatePage />,
      },
      {
        path: 'students/:id',
        element: <StudentDetailPage />,
      },
      {
        path: 'students/:id/edit',
        element: <StudentEditPage />,
      },
      {
        path: 'guardians',
        element: <GuardianListPage />,
      },
      {
        path: 'guardians/:id',
        element: <GuardianDetailPage />,
      },
      {
        path: 'staff',
        element: <StaffListPage />,
      },
      {
        path: 'staff/new',
        element: <StaffCreatePage />,
      },
      {
        path: 'staff/:id',
        element: <StaffDetailPage />,
      },
      {
        path: 'staff/:id/edit',
        element: <StaffEditPage />,
      },
      {
        path: 'attendance',
        element: <AttendancePage />,
      },
      {
        path: 'holidays',
        element: <HolidaysPage />,
      },
      {
        path: 'leaves',
        element: <LeavesPage />,
      },
      {
        path: 'timetables',
        element: <TimetablesPage />,
      },
      {
        path: 'activity-logs',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <ActivityLogsPage />
          </ProtectedRoute>
        ),
      },
      {
        path: '*',
        element: <NotFoundPage />,
      },
    ],
  },
])

export default router
