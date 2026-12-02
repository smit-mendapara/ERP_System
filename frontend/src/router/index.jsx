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
import AdmissionDashboardPage from '../features/admissions/pages/AdmissionDashboardPage'
import EnquiryListPage from '../features/admissions/pages/EnquiryListPage'
import ApplicationListPage from '../features/admissions/pages/ApplicationListPage'
import ApplicationDetailPage from '../features/admissions/pages/ApplicationDetailPage'
import StudentInviteAcceptPage from '../features/admissions/pages/StudentInviteAcceptPage'
import PublicEnquiryPage from '../features/admissions/pages/PublicEnquiryPage'
import PublicApplicationPage from '../features/admissions/pages/PublicApplicationPage'
import PromotionDashboardPage from '../features/promotions/pages/PromotionDashboardPage'
import PromotionProcessingPage from '../features/promotions/pages/PromotionProcessingPage'
import PromotionHistoryPage from '../features/promotions/pages/PromotionHistoryPage'
import LibraryManagementPage from '../features/library/pages/LibraryManagementPage'
import BorrowerPortalPage from '../features/library/pages/BorrowerPortalPage'
import CertificatesManagementPage from '../features/certificates/pages/CertificatesManagementPage'
import MyCertificatesPage from '../features/certificates/pages/MyCertificatesPage'
import PublicVerificationPage from '../features/certificates/pages/PublicVerificationPage'
import AlumniManagementPage from '../features/alumni/pages/AlumniManagementPage'
import MyAlumniProfilePage from '../features/alumni/pages/MyAlumniProfilePage'
import MyBatchmatesPage from '../features/alumni/pages/MyBatchmatesPage'
import SchoolNewsPlaceholderPage from '../features/alumni/pages/SchoolNewsPlaceholderPage'
import NoticeManagementPage from '../features/notices/pages/NoticeManagementPage'
import PortalNoticesPage from '../features/notices/pages/PortalNoticesPage'
import EventManagementPage from '../features/events/pages/EventManagementPage'
import CalendarPage from '../features/events/pages/CalendarPage'
import PortalEventsPage from '../features/events/pages/PortalEventsPage'
import GuardianInviteAcceptPage from '../features/guardians/pages/GuardianInviteAcceptPage'
import FeeManagementPage from '../features/fees/pages/FeeManagementPage'
import MyFeesPage from '../features/fees/pages/MyFeesPage'
import ExamManagementPage from '../features/exams/pages/ExamManagementPage'
import TeacherExamsPage from '../features/exams/pages/TeacherExamsPage'
import PortalResultsPage from '../features/exams/pages/PortalResultsPage'
import ReportsIndexPage from '../features/reports/pages/ReportsIndexPage'
import CrossModuleReportPage from '../features/reports/pages/CrossModuleReportPage'

function NotFoundPage() {
  return (
    <div className="py-16 text-center space-y-4">
      <div className="h-16 w-16 bg-muted text-muted-foreground rounded-2xl mx-auto flex items-center justify-center font-bold text-xl border border-border">
        404
      </div>
      <h2 className="text-2xl font-bold text-foreground">Page Not Found</h2>
      <p className="text-sm text-muted-foreground max-w-sm mx-auto">
        The requested resource or management view does not exist or has moved.
      </p>
      <div>
        <Link
          to="/"
          className="inline-block px-4 py-2 text-sm font-semibold text-white bg-primary rounded-xl hover:bg-primary/90 shadow-xs transition"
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
    path: '/student-invite/:token',
    element: <StudentInviteAcceptPage />,
  },
  {
    path: '/guardian-invite/:token',
    element: <GuardianInviteAcceptPage />,
  },
  {
    path: '/admissions/enquiry',
    element: <PublicEnquiryPage />,
  },
  {
    path: '/admissions/apply',
    element: <PublicApplicationPage />,
  },
  {
    path: '/verify/:code',
    element: <PublicVerificationPage />,
  },
  {
    path: '/',
    element: (
      <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher', 'Librarian', 'Accountant', 'Student', 'Guardian', 'Parent', 'Alumni']}>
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
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <SchoolSettingsPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'academics',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <AcademicManagementPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'students',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher']}>
            <StudentListPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'students/new',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <StudentCreatePage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'students/:id',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher']}>
            <StudentDetailPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'students/:id/edit',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <StudentEditPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'guardians',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher']}>
            <GuardianListPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'guardians/:id',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher']}>
            <GuardianDetailPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'staff',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <StaffListPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'staff/new',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <StaffCreatePage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'staff/:id',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <StaffDetailPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'staff/:id/edit',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <StaffEditPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'attendance',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher']}>
            <AttendancePage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'holidays',
        element: (
          <ProtectedRoute disallowAlumni allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher', 'Student', 'Guardian', 'Parent', 'Staff', 'Accountant', 'Librarian']}>
            <HolidaysPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'leaves',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher', 'Accountant', 'Librarian', 'Staff']}>
            <LeavesPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'timetables',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher', 'Student', 'Guardian', 'Parent']}>
            <TimetablesPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'admissions',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <AdmissionDashboardPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'admissions/enquiries',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <EnquiryListPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'admissions/applications',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <ApplicationListPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'admissions/applications/:id',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <ApplicationDetailPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'promotions',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <PromotionDashboardPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'promotions/process',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <PromotionProcessingPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'promotions/history',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin']}>
            <PromotionHistoryPage />
          </ProtectedRoute>
        ),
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
        path: 'library',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Librarian']}>
            <LibraryManagementPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'my-library',
        element: (
          <ProtectedRoute disallowAlumni allowedRoles={['School Admin', 'Admin', 'Teacher', 'Student', 'Staff']}>
            <BorrowerPortalPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'certificates',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <CertificatesManagementPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'my-certificates',
        element: <MyCertificatesPage />,
      },
      {
        path: 'alumni',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <AlumniManagementPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'my-alumni-profile',
        element: <MyAlumniProfilePage />,
      },
      {
        path: 'my-batchmates',
        element: <MyBatchmatesPage />,
      },
      {
        path: 'school-news',
        element: <SchoolNewsPlaceholderPage />,
      },
      {
        path: 'notices',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher']}>
            <NoticeManagementPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'portal/notices',
        element: <PortalNoticesPage />,
      },
      {
        path: 'events',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Teacher']}>
            <EventManagementPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'calendar',
        element: <CalendarPage />,
      },
      {
        path: 'portal/events',
        element: <PortalEventsPage />,
      },
      {
        path: 'fees',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Accountant']}>
            <FeeManagementPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'portal/fees',
        element: (
          <ProtectedRoute allowedRoles={['Guardian', 'Parent']}>
            <MyFeesPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'exams',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal']}>
            <ExamManagementPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'teacher/exams',
        element: (
          <ProtectedRoute allowedRoles={['Teacher']}>
            <TeacherExamsPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'portal/results',
        element: (
          <ProtectedRoute allowedRoles={['Student', 'Guardian', 'Parent']}>
            <PortalResultsPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'reports',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Accountant', 'Teacher', 'Student', 'Guardian', 'Parent']}>
            <ReportsIndexPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'reports/:reportSlug',
        element: (
          <ProtectedRoute allowedRoles={['School Admin', 'Admin', 'Principal', 'Accountant', 'Teacher', 'Student', 'Guardian', 'Parent']}>
            <CrossModuleReportPage />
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
