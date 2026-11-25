import React from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../../auth/context/AuthContext'
import { useChild } from '../../auth/context/ChildContext'
import Badge from '../../../components/ui/Badge'

export function OverviewPage() {
  const { user, roles } = useAuth()
  const { portalChildren, selectedChild, selectedChildId, setSelectedChildId } = useChild()
  const displayName = user?.full_name || user?.username || 'Administrator'
  const primaryRole = roles[0] || 'School Admin'
  const isPortalUser =
    Boolean(user?.is_guardian || user?.is_student) ||
    roles.some((r) => ['Student', 'Guardian', 'Parent'].includes(r))

  if (isPortalUser) {
    return (
      <div className="space-y-6">
        <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
                {primaryRole}
              </span>
              <span className="text-xs text-slate-400">Family &amp; Student Portal</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              Welcome, {displayName}
            </h1>
            <p className="mt-1 text-sm text-slate-600 max-w-2xl">
              {user?.is_guardian
                ? 'Switch between your children below to view their academic records, certificates, notices, and school events.'
                : 'Access your certificates, notices, library borrowings, and school events from your student portal.'}
            </p>
          </div>

          {portalChildren.length > 0 && (
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-3.5 min-w-[240px]">
              <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                {portalChildren.length > 1 ? 'Select Child' : 'Student Profile'}
              </label>
              {portalChildren.length > 1 ? (
                <select
                  value={selectedChildId}
                  onChange={(e) => setSelectedChildId(e.target.value)}
                  className="w-full text-sm font-semibold text-slate-900 bg-white border border-slate-300 rounded-lg px-3 py-2"
                >
                  {portalChildren.map((child) => (
                    <option key={child.id} value={child.id}>
                      {child.full_name} ({child.admission_number})
                    </option>
                  ))}
                </select>
              ) : (
                <div className="text-sm font-semibold text-slate-900">
                  {selectedChild?.full_name}{' '}
                  <span className="text-xs font-mono text-slate-500">({selectedChild?.admission_number})</span>
                </div>
              )}
              {selectedChild?.current_class_name && (
                <p className="text-xs text-slate-500 mt-1">Class: {selectedChild.current_class_name}</p>
              )}
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Link
            to="/my-certificates"
            className="p-6 rounded-2xl bg-white border border-slate-200 shadow-xs hover:border-indigo-300 transition-all"
          >
            <h3 className="font-bold text-slate-900 text-lg">My Certificates</h3>
            <p className="text-sm text-slate-600 mt-1">
              View, request, and download official school certificates for {selectedChild?.full_name || 'your student'}.
            </p>
          </Link>
          <Link
            to="/portal/notices"
            className="p-6 rounded-2xl bg-white border border-slate-200 shadow-xs hover:border-indigo-300 transition-all"
          >
            <h3 className="font-bold text-slate-900 text-lg">Notice Board</h3>
            <p className="text-sm text-slate-600 mt-1">
              Read school announcements and class-specific circulars.
            </p>
          </Link>
          <Link
            to="/portal/events"
            className="p-6 rounded-2xl bg-white border border-slate-200 shadow-xs hover:border-indigo-300 transition-all"
          >
            <h3 className="font-bold text-slate-900 text-lg">Events &amp; Calendar</h3>
            <p className="text-sm text-slate-600 mt-1">
              Stay updated on upcoming school events, PTMs, and holidays.
            </p>
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
              {primaryRole}
            </span>
            <span className="text-xs text-slate-400">Institutional Workspace</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            Welcome back, {displayName}
          </h1>
          <p className="mt-1 text-sm text-slate-600 max-w-2xl">
            Manage your school profile, operating schedule, and K–12 academic hierarchy from the centralized administrative console.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/settings"
            className="px-4 py-2 text-sm font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-xl transition"
          >
            School Profile
          </Link>
          <Link
            to="/academics"
            className="px-4 py-2 text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-xl shadow-xs transition"
          >
            Academic Sessions
          </Link>
        </div>
      </div>

      {/* Quick Action & Status Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Module Card 1: School Settings */}
        <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-xs hover:border-indigo-200 transition-all flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="h-12 w-12 rounded-xl bg-indigo-50 border border-indigo-100 flex items-center justify-center text-indigo-600">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                </svg>
              </div>
              <Badge variant="primary">Module Ready</Badge>
            </div>
            <h3 className="font-bold text-slate-900 text-lg">School Settings & Profile</h3>
            <p className="text-sm text-slate-600 mt-2 leading-relaxed">
              Maintain school identity, official campus location, institutional logo, primary contacts, and the 7-day weekly schedule.
            </p>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs text-slate-400 font-medium">Single-School Scope</span>
            <Link
              to="/settings"
              className="inline-flex items-center text-sm font-semibold text-indigo-600 hover:text-indigo-700 group"
            >
              <span>Manage Settings</span>
              <svg className="w-4 h-4 ml-1 group-hover:translate-x-0.5 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </Link>
          </div>
        </div>

        {/* Module Card 2: Academic Hierarchy */}
        <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-xs hover:border-emerald-200 transition-all flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="h-12 w-12 rounded-xl bg-emerald-50 border border-emerald-100 flex items-center justify-center text-emerald-600">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                </svg>
              </div>
              <Badge variant="success">Module Ready</Badge>
            </div>
            <h3 className="font-bold text-slate-900 text-lg">Academic Hierarchy</h3>
            <p className="text-sm text-slate-600 mt-2 leading-relaxed">
              Configure academic year sessions, non-overlapping terms, K–12 grade levels (Nursery to 12th), section cohorts, and curriculum.
            </p>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs text-slate-400 font-medium">K–12 Structure</span>
            <Link
              to="/academics"
              className="inline-flex items-center text-sm font-semibold text-emerald-600 hover:text-emerald-700 group"
            >
              <span>Manage Academics</span>
              <svg className="w-4 h-4 ml-1 group-hover:translate-x-0.5 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </Link>
          </div>
        </div>

        {/* Module Card 3: Student Information Management */}
        <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-xs hover:border-violet-200 transition-all flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="h-12 w-12 rounded-xl bg-violet-50 border border-violet-100 flex items-center justify-center text-violet-600">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 14l9-5-9-5-9 5 9 5z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 14l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14z" />
                </svg>
              </div>
              <Badge variant="primary">Module Ready</Badge>
            </div>
            <h3 className="font-bold text-slate-900 text-lg">Student Directory</h3>
            <p className="text-sm text-slate-600 mt-2 leading-relaxed">
              Register students, manage academic year placements, track enrollment history, upload documents, and control account lifecycles.
            </p>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs text-slate-400 font-medium">Students</span>
            <Link
              to="/students"
              className="inline-flex items-center text-sm font-semibold text-violet-600 hover:text-violet-700 group"
            >
              <span>View Directory</span>
              <svg className="w-4 h-4 ml-1 group-hover:translate-x-0.5 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </Link>
          </div>
        </div>
      </div>

      {/* Institutional Architecture Note */}
      <div className="p-6 rounded-2xl bg-slate-900 text-white shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 border border-indigo-400/30">
                Security Architecture
              </span>
              <span className="text-xs text-slate-400">Strict Role Separation</span>
            </div>
            <p className="text-sm font-medium text-slate-200">
              School Admins operate through this SaaS interface with session-backed security.
            </p>
            <p className="text-xs text-slate-400">
              Super Administrator infrastructure accounts remain isolated in Django Admin (/admin/) and cannot access application views.
            </p>
          </div>
          <div className="shrink-0">
            <span className="inline-flex items-center text-xs font-medium text-slate-400 bg-slate-800 px-3 py-1.5 rounded-lg border border-slate-700">
              Logged in as: {user?.username}
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}

export default OverviewPage

