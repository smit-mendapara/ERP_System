import { useState, useRef } from 'react'
import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../../features/auth/context/AuthContext'
import { useChild } from '../../features/auth/context/ChildContext'
import showToast from '@/utils/toast'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
export function AppShell() {
  const { user, roles, logout } = useAuth()
  const { portalChildren, selectedChildId, setSelectedChildId } = useChild()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const desktopNavRef = useRef(null)
  const mobileNavRef = useRef(null)
  const navigate = useNavigate()
  const location = useLocation()

  const handleLogout = async () => {
    await logout()
    showToast.success('Logged out successfully.')
    navigate('/login', { replace: true, state: {} })
  }

  const isSchoolAdmin = roles.some((r) => ['School Admin', 'Admin'].includes(r))
  const isPrincipal = roles.includes('Principal')
  const isAccountant = roles.includes('Accountant')
  const isTeacher = roles.includes('Teacher')
  const isClassTeacher = Boolean(user?.is_class_teacher)
  const isSubjectTeacherOnly = isTeacher && !isClassTeacher
  const isAlumni = Boolean(user?.is_alumni) || roles.includes('Alumni')
  const isLibrarian = !isAlumni && (roles.includes('Librarian') || isSchoolAdmin)
  const isStudentOrParent = !isAlumni && roles.some((r) => ['Student', 'Guardian', 'Parent'].includes(r))
  const isParent = !isAlumni && (Boolean(user?.is_guardian) || roles.some((r) => ['Guardian', 'Parent'].includes(r)))
  const isStudent = !isAlumni && (Boolean(user?.is_student) || roles.includes('Student'))
  const isBorrower = !isAlumni && (Boolean(user?.has_borrower_profile) || roles.some((r) => ['Student', 'Teacher', 'Staff'].includes(r)))
  const isPortalReader = roles.some((r) => ['Student', 'Guardian', 'Parent', 'Staff', 'Alumni'].includes(r)) || isAlumni
  const isParentOnly = (Boolean(user?.is_guardian) || roles.some((r) => ['Guardian', 'Parent'].includes(r))) && !user?.is_student && !roles.includes('Student') && !isAlumni

  const canManageFees = !isAlumni && (isSchoolAdmin || isPrincipal || isAccountant)
  const canManageExams = !isAlumni && (isSchoolAdmin || isPrincipal)
  const canViewReports = !isSchoolAdmin && !isAlumni && (isPrincipal || isAccountant || (isTeacher && isClassTeacher) || isStudentOrParent)
  const canManageCertificates = !isAlumni && (isSchoolAdmin || isPrincipal)
  const canManageAlumni = !isAlumni && (isSchoolAdmin || isPrincipal)
  const canManageNotices = !isAlumni && (isSchoolAdmin || isPrincipal || isTeacher)
  const canManageEvents = !isAlumni && (isSchoolAdmin || isPrincipal || isTeacher)
  const canViewAcademics = !isAlumni && (isSchoolAdmin || isPrincipal)
  const canViewTimetables = !isAccountant && !isAlumni && (isSchoolAdmin || isPrincipal || isTeacher || isStudentOrParent)
  const canViewStudents = !isAccountant && !isParent && !isStudent && !isAlumni && (isSchoolAdmin || isPrincipal || isTeacher)
  const canViewGuardians = !isParent && !isStudent && !isAlumni && (isSchoolAdmin || isPrincipal || isSubjectTeacherOnly)
  const canViewStaff = !isAlumni && (isSchoolAdmin || isPrincipal)
  const canViewAttendance = !isAccountant && !isParent && !isStudent && !isAlumni && (isSchoolAdmin || isPrincipal || (isTeacher && isClassTeacher))
  const canViewHolidays = !isAlumni
  const canViewStaffLeaves = !isParent && !isStudent && !isAlumni && (isSchoolAdmin || isPrincipal || isTeacher || isAccountant || isLibrarian || roles.includes('Staff'))
  const canManageSettings = !isAlumni && isSchoolAdmin

  const feeManagementItem = {
    name: 'Fee Management',
    to: '/fees',
    exact: false,
    icon: (
      <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  }

  const navItems = [
    {
      name: 'Overview',
      to: '/',
      exact: true,
      icon: (
        <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
        </svg>
      ),
    },
    ...(isAccountant ? [feeManagementItem] : []),
    ...(canViewAcademics
      ? [
        {
          name: 'Academic Management',
          to: '/academics',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canViewTimetables
      ? [
        {
          name: 'Timetables',
          to: '/timetables',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canViewStudents
      ? [
        {
          name: 'Students',
          to: '/students',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 14l9-5-9-5-9 5 9 5z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 14l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canViewGuardians
      ? [
        {
          name: 'Guardians',
          to: '/guardians',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canViewStaff
      ? [
        {
          name: 'Staff Management',
          to: '/staff',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canViewAttendance
      ? [
        {
          name: 'Attendance',
          to: '/attendance',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canViewHolidays
      ? [
        {
          name: 'Holiday Master',
          to: '/holidays',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canViewStaffLeaves
      ? [
        {
          name: 'Staff Leaves',
          to: '/leaves',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isSchoolAdmin
      ? [
        {
          name: 'Admissions',
          to: '/admissions',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M18 9v3m0 0v3m0-3h3m-3 0h-3m-2-5a4 4 0 11-8 0 4 4 0 018 0zM3 20a6 6 0 0112 0v1H3v-1z" />
            </svg>
          ),
        },
        {
          name: 'Promotions',
          to: '/promotions',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canManageCertificates
      ? [
        {
          name: 'Certificates',
          to: '/certificates',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canManageAlumni
      ? [
        {
          name: 'Alumni',
          to: '/alumni',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 14l9-5-9-5-9 5 9 5z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 14l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canManageNotices
      ? [
        {
          name: 'Notice Board',
          to: '/notices',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M11 5.882V19.24a1.76 1.76 0 01-3.417.592l-2.147-6.15M18 13a3 3 0 100-6M5.436 13.683A4.001 4.001 0 017 6h1.832c4.1 0 7.625-1.234 9.168-3v14c-1.543-1.766-5.067-3-9.168-3H7a3.988 3.988 0 01-1.564-.317z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isPortalReader && !canManageNotices && !isAlumni
      ? [
        {
          name: 'Notice Board',
          to: '/portal/notices',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canManageEvents
      ? [
        {
          name: 'Events & Calendar',
          to: '/events',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isPortalReader && !canManageEvents
      ? [
        {
          name: 'Events & Calendar',
          to: '/portal/events',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(!isAccountant && canManageFees ? [feeManagementItem] : []),
    ...(canManageExams
      ? [
        {
          name: 'Examination',
          to: '/exams',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isTeacher
      ? [
        {
          name: 'My Exams',
          to: '/teacher/exams',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isStudentOrParent && !isAlumni
      ? [
        {
          name: 'Exam Results',
          to: '/portal/results',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isParentOnly
      ? [
        {
          name: 'My Fees',
          to: '/portal/fees',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isStudentOrParent
      ? [
        {
          name: 'My Certificates',
          to: '/my-certificates',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isAlumni
      ? [
        {
          name: 'My Alumni Profile',
          to: '/my-alumni-profile',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
            </svg>
          ),
        },
        {
          name: 'My Batchmates',
          to: '/my-batchmates',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
          ),
        },
        {
          name: 'School News',
          to: '/school-news',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1m2 13a2 2 0 01-2-2V7m2 13a2 2 0 002-2V9a2 2 0 00-2-2h-2m-4-3H9M7 16h6M7 8h6v4H7V8z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isLibrarian
      ? [
        {
          name: 'Library',
          to: '/library',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isBorrower
      ? [
        {
          name: 'My Library',
          to: '/my-library',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8 14v3m4-3v3m4-3v3M3 21h18M3 10h18M3 7l9-4 9 4M4 10h16v11H4V10z" />
            </svg>
          ),
        },
      ]
      : []),
    ...(isSchoolAdmin
      ? [
        {
          name: 'Activity Logs',
          to: '/activity-logs',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
            </svg>
          ),
        },
      ]
      : []),
    ...(canManageSettings
      ? [
        {
          name: 'School Settings',
          to: '/settings',
          exact: false,
          icon: (
            <svg className="w-5 h-5 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
            </svg>
          ),
        },
      ]
      : []),
  ]

  const getPageTitle = () => {
    if (location.pathname === '/') return 'Overview'
    if (location.pathname.startsWith('/settings')) return 'School Settings'
    if (location.pathname.startsWith('/academics')) return 'Academic Management'
    if (location.pathname.startsWith('/students')) return 'Student Information Management'
    if (location.pathname.startsWith('/guardians')) return 'Parent & Guardian Management'
    if (location.pathname.startsWith('/staff')) return 'Staff Management'
    if (location.pathname.startsWith('/attendance')) return 'Attendance Management'
    if (location.pathname.startsWith('/holidays')) return 'Holiday Master'
    if (location.pathname.startsWith('/leaves')) return 'Staff Leave Management'
    if (location.pathname.startsWith('/timetables')) return 'Timetable Management'
    if (location.pathname.startsWith('/admissions')) return 'Admission Management'
    if (location.pathname.startsWith('/promotions')) return 'Promotion Management'
    if (location.pathname.startsWith('/activity-logs')) return 'Activity Logs — Audit Trail'
    if (location.pathname.startsWith('/library')) return 'Library Management'
    if (location.pathname.startsWith('/my-library')) return 'My Library — Borrower Portal'
    if (location.pathname.startsWith('/certificates')) return 'Certificate Management'
    if (location.pathname.startsWith('/my-certificates')) return 'My Certificates — Attestation Portal'
    if (location.pathname.startsWith('/alumni')) return 'Alumni Management'
    if (location.pathname.startsWith('/my-alumni-profile')) return 'My Alumni Profile'
    if (location.pathname.startsWith('/my-batchmates')) return 'My Batchmates — Cohort Directory'
    if (location.pathname.startsWith('/notices')) return 'Notice Board Management'
    if (location.pathname.startsWith('/portal/notices')) return 'Notice Board'
    if (location.pathname.startsWith('/school-news')) return 'School News & Announcements'
    if (location.pathname.startsWith('/events')) return 'Events Management'
    if (location.pathname.startsWith('/calendar')) return 'School Calendar'
    if (location.pathname.startsWith('/portal/events')) return 'Upcoming Events'
    if (location.pathname.startsWith('/fees')) return 'Fee Management'
    if (location.pathname.startsWith('/portal/fees')) return 'My Fees & Receipts'
    if (location.pathname.startsWith('/exams')) return 'Examination Management'
    if (location.pathname.startsWith('/teacher/exams')) return 'My Exams & Marks Entry'
    if (location.pathname.startsWith('/portal/results')) return 'Examination Results'
    if (location.pathname.startsWith('/reports')) return 'Centralised Reports'
    return 'Dashboard'
  }

  const primaryRole = roles[0] || 'User'
  const displayName = user?.full_name || user?.username || 'User'
  const userInitial = displayName.charAt(0).toUpperCase()

  return (
    <div className="min-h-screen flex bg-muted/50 text-foreground">
      {/* Mobile Drawer Backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 backdrop-blur-xs lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Mobile Drawer */}
      <div
        className={`fixed inset-y-0 left-0 z-50 w-72 bg-background border-r border-border transform transition-transform duration-200 ease-in-out lg:hidden flex flex-col ${mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
          }`}
      >
        {/* Mobile Drawer Header */}
        <div className="h-16 shrink-0 flex items-center justify-between px-6 border-b border-border">
          <div className="flex items-center space-x-3">
            <div className="h-9 w-9 rounded-xl bg-primary text-white flex items-center justify-center font-bold">
              ERP
            </div>
            <span className="font-bold text-foreground tracking-tight text-lg">School ERP</span>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="text-muted-foreground hover:text-muted-foreground p-1"
          >
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Scrollable Navigation Links in Mobile Drawer */}
        <div ref={mobileNavRef} className="flex-1 min-h-0 overflow-y-auto p-4 custom-scrollbar">
          <nav className="space-y-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.exact}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `flex items-center px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${isActive
                    ? 'bg-primary/10 text-primary font-semibold shadow-2xs'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  }`
                }
              >
                {item.icon}
                <span>{item.name}</span>
              </NavLink>
            ))}
          </nav>
        </div>

        {/* User Card in Mobile Drawer */}
        <div className="shrink-0 p-4 border-t border-border bg-muted/50">
          <div className="flex items-center space-x-3 mb-3">
            <div className="h-10 w-10 rounded-full bg-primary text-white font-bold flex items-center justify-center text-sm shadow-xs">
              {userInitial}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-foreground truncate">{displayName}</p>
              <p className="text-xs text-muted-foreground truncate">@{user?.username}</p>
            </div>
          </div>
          <div className="flex items-center justify-between pt-2">
            <Badge variant="primary">{primaryRole}</Badge>
            <button
              type="button"
              onClick={handleLogout}
              className="text-xs font-medium text-destructive hover:text-destructive p-1 flex items-center"
            >
              Sign out
            </button>
          </div>
        </div>
      </div>

      {/* Persistent Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 bg-background border-r border-border sticky top-0 h-screen z-30">
        {/* Sidebar Header */}
        <div
          onWheel={(e) => {
            if (desktopNavRef.current) desktopNavRef.current.scrollTop += e.deltaY
          }}
          className="h-16 shrink-0 flex items-center px-6 border-b border-border space-x-3"
        >
          <div className="h-9 w-9 rounded-xl bg-primary text-white flex items-center justify-center font-bold shadow-xs">
            ERP
          </div>
          <div className="flex flex-col">
            <span className="font-bold text-foreground tracking-tight text-base leading-none">School ERP</span>
            <span className="text-[10px] text-muted-foreground font-medium tracking-wide uppercase mt-1">Administration</span>
          </div>
        </div>

        {/* Desktop Nav Items - Scrollable */}
        <div
          ref={desktopNavRef}
          className="flex-1 min-h-0 overflow-y-auto p-4 custom-scrollbar"
        >
          <p className="px-3 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase mb-2">
            Management
          </p>
          <nav className="space-y-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.exact}
                className={({ isActive }) =>
                  `flex items-center px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${isActive
                    ? 'bg-primary/10 text-primary font-semibold shadow-2xs'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  }`
                }
              >
                {item.icon}
                <span>{item.name}</span>
              </NavLink>
            ))}
          </nav>
        </div>

        {/* User Card at bottom of Desktop Sidebar - Pinned & Always Accessible */}
        <div
          onWheel={(e) => {
            if (desktopNavRef.current) desktopNavRef.current.scrollTop += e.deltaY
          }}
          className="shrink-0 p-3.5 border border-border bg-muted/50 m-3 rounded-xl shadow-2xs"
        >
          <div className="flex items-center space-x-3">
            <div className="h-9 w-9 rounded-full bg-primary text-white font-bold flex items-center justify-center text-sm shadow-xs shrink-0">
              {userInitial}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-foreground truncate leading-snug">{displayName}</p>
              <p className="text-xs text-muted-foreground truncate leading-tight">@{user?.username}</p>
            </div>
          </div>
          <div className="mt-2.5 pt-2 border-t border-border/80 flex items-center justify-between">
            <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-primary/10 text-primary border border-primary/30">
              {primaryRole}
            </span>
            <button
              type="button"
              onClick={handleLogout}
              className="text-xs font-semibold text-muted-foreground hover:text-destructive transition flex items-center gap-1"
              title="Sign out"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
              <span>Logout</span>
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Header Bar */}
        <header className="h-16 bg-background border-b border-border sticky top-0 z-20 flex items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center space-x-3">
            {/* Mobile Hamburger Button */}
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted"
              aria-label="Open navigation menu"
            >
              <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>

            {/* Breadcrumb Context */}
            <div className="flex items-center space-x-2 text-sm">
              <span className="text-muted-foreground font-medium hidden sm:inline">School Admin</span>
              <span className="text-muted-foreground/70 hidden sm:inline">/</span>
              <span className="font-semibold text-foreground">{getPageTitle()}</span>
            </div>
          </div>

          {/* Right Header: Child selector (parents), Calendar icon button, role indicator */}
          <div className="flex items-center space-x-3">
            {user?.is_guardian && portalChildren.length > 0 && (
              <div className="flex items-center gap-1.5 bg-muted/50 border border-border rounded-xl px-2.5 py-1.5">
                <span className="text-[11px] font-semibold text-muted-foreground uppercase hidden md:inline">
                  Child:
                </span>
                {portalChildren.length > 1 ? (
                  <AppSelect
                    value={selectedChildId}
                    onChange={(e) => setSelectedChildId(e.target.value)}
                    aria-label="Select Child"
                    className="text-xs font-semibold text-foreground bg-transparent focus:outline-hidden cursor-pointer"
                  >
                    {portalChildren.map((child) => (
                      <option key={child.id} value={child.id}>
                        {child.full_name} ({child.admission_number})
                      </option>
                    ))}
                  </AppSelect>
                ) : (
                  <span className="text-xs font-semibold text-foreground">
                    {portalChildren[0].full_name}
                  </span>
                )}
              </div>
            )}

            <NavLink
              to="/calendar"
              title="Open School Calendar"
              className={({ isActive }) =>
                `p-2 rounded-xl border transition-all flex items-center gap-1.5 text-xs font-semibold ${isActive
                  ? 'bg-primary/10 text-primary border-primary/30 shadow-2xs'
                  : 'bg-muted/50 border-border text-muted-foreground hover:text-primary hover:bg-primary/10/50 hover:border-primary/30'
                }`
              }
            >
              <svg className="w-4 h-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
              <span className="hidden sm:inline">Calendar</span>
            </NavLink>

            <span className="text-xs px-2.5 py-1 font-medium rounded-full bg-primary/10 text-primary border border-primary/30">
              {primaryRole}
            </span>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>

        {/* Footer */}
        <footer className="border-t border-border bg-background py-4 px-6 text-center text-xs text-muted-foreground">
          School ERP Architecture &bull; Single-School K–12 Management Platform
        </footer>
      </div>
    </div>
  )
}

export default AppShell

