import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { useAuth } from '../../auth/context/AuthContext'
import { useChild } from '../../auth/context/ChildContext'
import dashboardApi from '../api/dashboardApi'

import AppSelect from '@/components/ui/AppSelect'
const formatPaise = (paise) => {
  const num = Number(paise || 0) / 100
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(num)
}

function WidgetCard({ title, value, trend, link }) {
  const content = (
    <>
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">{title}</span>
        {link && <span className="text-xs font-semibold text-primary">Open →</span>}
      </div>
      <div className="text-2xl font-extrabold text-foreground">{value ?? '—'}</div>
      <div className="text-xs text-muted-foreground">{trend || 'No data'}</div>
    </>
  )

  if (!link) {
    return (
      <div className="bg-background p-5 rounded-2xl border border-border shadow-xs flex flex-col justify-between gap-3">
        {content}
      </div>
    )
  }

  return (
    <Link
      to={link}
      className="bg-background p-5 rounded-2xl border border-border shadow-xs hover:border-primary/30 transition-all flex flex-col justify-between gap-3"
    >
      {content}
    </Link>
  )
}

export function OverviewPage() {
  const { user, roles } = useAuth()
  const { portalChildren, selectedChildId, setSelectedChildId } = useChild()
  const displayName = user?.full_name || user?.username || 'User'
  const primaryRole = roles[0] || 'User'

  const { data, isLoading, isError } = useQuery({
    queryKey: ['dashboard', user?.id, primaryRole],
    queryFn: dashboardApi.getDashboard,
  })

  if (isLoading) {
    return <div className="p-8 text-xs text-muted-foreground">Loading dashboard aggregates...</div>
  }

  if (isError || !data) {
    return (
      <div className="p-6 rounded-2xl bg-rose-50 border border-rose-200 text-xs text-rose-800">
        Unable to load dashboard widgets. Please refresh or try again later.
      </div>
    )
  }

  const role = data.role
  const w = data.widgets || {}

  if (role === 'alumni_portal') {
    return (
      <div className="space-y-6">
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs">
          <h1 className="text-2xl font-extrabold text-foreground">Welcome, {displayName}</h1>
          <p className="text-xs text-muted-foreground mt-1">Alumni Portal — Notices, Events &amp; Certificate Requests</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <WidgetCard title="Certificates" value="Request Certificate" trend={w['certificates.shortcut']?.trend} link="/my-certificates" />
          <div className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-xs font-semibold text-muted-foreground uppercase">School News</span>
              <Link to="/school-news" className="text-xs font-semibold text-primary">Open →</Link>
            </div>
            {(w['notices.latest_3']?.value || []).length === 0 ? (
              <p className="text-xs text-muted-foreground">No published notices.</p>
            ) : (
              w['notices.latest_3'].value.map((n) => <div key={n.id} className="text-xs text-foreground truncate">• {n.title}</div>)
            )}
          </div>
          <div className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-xs font-semibold text-muted-foreground uppercase">Upcoming Events</span>
              <Link to="/portal/events" className="text-xs font-semibold text-primary">Open →</Link>
            </div>
            {(w['events.upcoming_3']?.value || []).length === 0 ? (
              <p className="text-xs text-muted-foreground">No upcoming events.</p>
            ) : (
              w['events.upcoming_3'].value.map((ev) => <div key={ev.id} className="text-xs text-foreground truncate">• {ev.title}</div>)
            )}
          </div>
        </div>
      </div>
    )
  }

  if (role === 'parent_portal') {
    const children = data.children || []
    const visibleChildren = selectedChildId && children.length > 1
      ? children.filter((c) => c.student_id === selectedChildId)
      : children
    const guardianData = user?.guardian_profile || data?.guardian_profile || {}

    return (
      <div className="space-y-6">
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-foreground">Welcome, {displayName}</h1>
            <p className="text-xs text-muted-foreground mt-1">Parent Portal — Child Academic, Attendance &amp; Fee Summary</p>
          </div>
          {portalChildren.length > 1 && (
            <AppSelect
              value={selectedChildId}
              onChange={(e) => setSelectedChildId(e.target.value)}
              className="px-3 py-2 text-xs font-semibold border border-border rounded-xl bg-background"
            >
              <option value="">All Children ({children.length})</option>
              {portalChildren.map((c) => (
                <option key={c.id} value={c.id}>{c.full_name} ({c.admission_number})</option>
              ))}
            </AppSelect>
          )}
        </div>

        {/* Parent Profile Card */}
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-border">
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 text-primary flex items-center justify-center font-bold text-xl shrink-0">
                {(guardianData?.full_name || displayName).charAt(0).toUpperCase()}
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-lg font-bold text-foreground">{guardianData?.full_name || displayName}</h2>
                  <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-600 border border-emerald-500/20">
                    Parent / Guardian
                  </span>
                </div>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {guardianData?.family_label ? `Family: ${guardianData.family_label}` : 'Registered Guardian Profile'}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <div className="px-3.5 py-2 rounded-xl bg-muted/60 text-xs">
                <span className="text-muted-foreground block text-[10px] uppercase font-semibold">Enrolled Children</span>
                <span className="font-bold text-foreground">{children.length} {children.length === 1 ? 'Child' : 'Children'}</span>
              </div>
              {guardianData?.occupation && (
                <div className="px-3.5 py-2 rounded-xl bg-muted/60 text-xs">
                  <span className="text-muted-foreground block text-[10px] uppercase font-semibold">Occupation</span>
                  <span className="font-bold text-foreground">{guardianData.occupation}</span>
                </div>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 pt-4 text-xs">
            <div>
              <span className="text-muted-foreground font-semibold uppercase text-[10px] tracking-wider block mb-0.5">Contact Phone</span>
              <span className="font-medium text-foreground">{guardianData?.mobile_number || 'Not provided'}</span>
            </div>
            <div>
              <span className="text-muted-foreground font-semibold uppercase text-[10px] tracking-wider block mb-0.5">Contact Email</span>
              <span className="font-medium text-foreground">{guardianData?.email || user?.email || 'Not provided'}</span>
            </div>
            <div>
              <span className="text-muted-foreground font-semibold uppercase text-[10px] tracking-wider block mb-0.5">Residential Address</span>
              <span className="font-medium text-foreground truncate block">{guardianData?.address || 'Not recorded'}</span>
            </div>
          </div>
        </div>

        {visibleChildren.map((child) => {
          const cw = child.widgets || {}
          return (
            <div key={child.student_id} className="bg-muted/50 p-5 rounded-2xl border border-border space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-bold text-foreground">{child.student_name}</h2>
                  <p className="text-xs text-muted-foreground">{child.admission_number} • {child.class_name}</p>
                </div>
                <Link to={`/reports/student-360?student_id=${child.student_id}`} className="text-xs font-semibold text-primary hover:underline">
                  Student 360° →
                </Link>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
                <WidgetCard title="Month Attendance" value={cw['attendance.this_month_pct']?.value != null ? `${cw['attendance.this_month_pct'].value}%` : 'N/A'} trend={cw['attendance.this_month_pct']?.trend} link={null} />
                <WidgetCard title="Fees Due" value={formatPaise(cw['fees.due']?.value)} trend={cw['fees.due']?.trend} link="/portal/fees" />
                <WidgetCard title="Fees Overdue" value={formatPaise(cw['fees.overdue']?.value)} trend={cw['fees.overdue']?.trend} link="/portal/fees" />
                <WidgetCard title="Last Exam" value={cw['exams.last_result']?.value || 'None'} trend={cw['exams.last_result']?.trend} link="/portal/results" />
                <WidgetCard title="Library Loans" value={cw['library.active_loans']?.value ?? 0} trend={cw['library.active_loans']?.trend} link="/my-library" />
              </div>
            </div>
          )
        })}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-xs font-semibold text-muted-foreground uppercase">School News</span>
              <Link to="/school-news" className="text-xs font-semibold text-primary">Open →</Link>
            </div>
            {(w['notices.latest_3']?.value || []).length === 0 ? (
              <p className="text-xs text-muted-foreground">No published notices.</p>
            ) : (
              w['notices.latest_3'].value.map((n) => <div key={n.id} className="text-xs text-foreground">• {n.title}</div>)
            )}
          </div>
          <div className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-xs font-semibold text-muted-foreground uppercase">Upcoming Events</span>
              <Link to="/portal/events" className="text-xs font-semibold text-primary">Open →</Link>
            </div>
            {(w['events.upcoming_3']?.value || []).length === 0 ? (
              <p className="text-xs text-muted-foreground">No upcoming events.</p>
            ) : (
              w['events.upcoming_3'].value.map((ev) => <div key={ev.id} className="text-xs text-foreground">• {ev.title}</div>)
            )}
          </div>
        </div>
      </div>
    )
  }

  if (role === 'student_portal') {
    return (
      <div className="space-y-6">
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs">
          <h1 className="text-2xl font-extrabold text-foreground">Welcome, {displayName}</h1>
          <p className="text-xs text-muted-foreground mt-1">
            Student Portal {data.student ? `• ${data.student.admission_number} • ${data.student.class_name}` : ''}
          </p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <WidgetCard title="Month Attendance" value={w['attendance.this_month_pct']?.value != null ? `${w['attendance.this_month_pct'].value}%` : 'N/A'} trend={w['attendance.this_month_pct']?.trend} link="/attendance" />
          <WidgetCard title="Fee Status (Read-Only)" value={formatPaise(w['fees.status_readonly']?.value)} trend="Contact parent portal for payment" link="/portal/notices" />
          <WidgetCard title="Last Exam Result" value={w['exams.last_result']?.value || 'None'} trend={w['exams.last_result']?.trend} link="/portal/results" />
          <WidgetCard title="Active Library Loans" value={w['library.active_loans']?.value ?? 0} trend={w['library.active_loans']?.trend} link="/my-library" />
        </div>
      </div>
    )
  }

  const isClassTeacher = Boolean(user?.is_class_teacher || data?.is_class_teacher)

  // Teacher who is not a Class Teacher: 3 Cards (Profile description, Upcoming events, Latest notice)
  if (role === 'teacher' && !isClassTeacher) {
    const staff = user?.staff_profile || data?.staff_profile || {}
    const empId = staff.employee_id || 'N/A'
    const staffName = staff.full_name || displayName
    const classesTaught = staff.classes_taught || []
    const upcomingEvents = w['events.upcoming']?.value || []
    const latestNotices = w['notices.latest']?.value || []

    return (
      <div className="space-y-6">
        <div className="bg-background p-6 rounded-2xl border border-border shadow-xs">
          <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/30">
            Teacher
          </span>
          <h1 className="text-2xl font-extrabold text-foreground mt-2">Welcome back, {displayName}</h1>
          <p className="text-xs text-muted-foreground mt-1">Teacher Dashboard — Institutional overview, schedule, and announcements.</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Card 1: Profile Description (EMPID, Name, Classes taught) */}
          <div className="bg-background p-6 rounded-2xl border border-border shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-3 pb-4 border-b border-border">
                <div className="w-12 h-12 rounded-xl bg-primary/10 text-primary flex items-center justify-center font-bold text-lg shrink-0">
                  {staffName.charAt(0).toUpperCase()}
                </div>
                <div className="min-w-0">
                  <h2 className="text-base font-bold text-foreground truncate">{staffName}</h2>
                  <p className="text-xs text-muted-foreground font-mono mt-0.5">
                    EMP ID: <span className="font-semibold text-foreground">{empId}</span>
                  </p>
                </div>
              </div>

              <div className="mt-4">
                <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider block mb-2">
                  Classes Taught
                </span>
                {classesTaught.length === 0 ? (
                  <p className="text-xs text-muted-foreground italic">No classes currently assigned</p>
                ) : (
                  <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                    {classesTaught.map((cls, idx) => (
                      <div key={idx} className="flex items-center gap-2 px-3 py-2 rounded-xl bg-muted/60 text-xs font-medium text-foreground">
                        <span className="w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                        <span className="truncate">{cls}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Card 2: Upcoming Events */}
          <div className="bg-background p-6 rounded-2xl border border-border shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between pb-4 border-b border-border">
                <div className="flex items-center gap-2">
                  <span className="text-base">📅</span>
                  <h2 className="text-sm font-bold text-foreground">Upcoming Events</h2>
                </div>
                <Link to="/events" className="text-xs font-semibold text-primary hover:underline">
                  View All →
                </Link>
              </div>

              <div className="mt-4 space-y-3">
                {upcomingEvents.length === 0 ? (
                  <p className="text-xs text-muted-foreground italic">No upcoming events scheduled.</p>
                ) : (
                  upcomingEvents.map((evt) => (
                    <div key={evt.id} className="p-3 rounded-xl border border-border/80 hover:border-primary/40 transition bg-muted/30">
                      <p className="text-xs font-bold text-foreground line-clamp-1">{evt.title}</p>
                      <div className="flex items-center justify-between text-[11px] text-muted-foreground mt-1.5">
                        <span>{new Date(evt.start_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}</span>
                        {evt.category && (
                          <span className="px-1.5 py-0.5 rounded text-[10px] bg-primary/10 text-primary font-medium">
                            {evt.category}
                          </span>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          {/* Card 3: Latest Notice */}
          <div className="bg-background p-6 rounded-2xl border border-border shadow-xs flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between pb-4 border-b border-border">
                <div className="flex items-center gap-2">
                  <span className="text-base">📢</span>
                  <h2 className="text-sm font-bold text-foreground">Latest Notice</h2>
                </div>
                <Link to="/notices" className="text-xs font-semibold text-primary hover:underline">
                  View All →
                </Link>
              </div>

              <div className="mt-4 space-y-3">
                {latestNotices.length === 0 ? (
                  <p className="text-xs text-muted-foreground italic">No active announcements.</p>
                ) : (
                  latestNotices.map((n) => (
                    <div key={n.id} className="p-3 rounded-xl border border-border/80 hover:border-primary/40 transition bg-muted/30">
                      <p className="text-xs font-bold text-foreground line-clamp-1">{n.title}</p>
                      <span className="text-[11px] text-muted-foreground block mt-1.5">
                        {new Date(n.publish_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  // Staff / Admin / Principal / Accountant / Librarian / Teacher Dashboards
  const cards = []
  if (role === 'admin' || role === 'principal') {
    cards.push({ key: 'students.active', title: 'Active Students', val: w['students.active']?.value })
    if (role === 'admin') cards.push({ key: 'students.admissions_month', title: 'New Admissions (Month)', val: w['students.admissions_month']?.value })
    cards.push({ key: 'attendance.today_pct', title: "Today's Attendance", val: w['attendance.today_pct']?.value != null ? `${w['attendance.today_pct'].value}%` : 'N/A' })
    cards.push({ key: 'fees.collection_month', title: 'Collection This Month', val: formatPaise(w['fees.collection_month']?.value) })
    if (role === 'admin') {
      cards.push({ key: 'fees.outstanding_total', title: 'Outstanding Fees', val: formatPaise(w['fees.outstanding_total']?.value) })
      cards.push({ key: 'fees.overdue_count', title: 'Overdue Invoices', val: w['fees.overdue_count']?.value })
    }
    cards.push({ key: 'exams.pending_publish', title: 'Pending Exam Publishes', val: w['exams.pending_publish']?.value })
    if (role === 'admin') {
      cards.push({ key: 'exams.upcoming', title: 'Active Exams', val: w['exams.upcoming']?.value })
      cards.push({ key: 'library.issued_today', title: 'Books Issued Today', val: w['library.issued_today']?.value })
      cards.push({ key: 'certificates.issued_month', title: 'Certificates (Month)', val: w['certificates.issued_month']?.value })
    } else {
      cards.push({ key: 'exams.recently_published', title: 'Published Class Results', val: w['exams.recently_published']?.value })
    }
    cards.push({ key: 'library.overdue', title: 'Overdue Library Loans', val: w['library.overdue']?.value })
  } else if (role === 'accountant') {
    cards.push({ key: 'fees.collection_today', title: 'Collection Today', val: formatPaise(w['fees.collection_today']?.value) })
    cards.push({ key: 'fees.collection_month', title: 'Collection This Month', val: formatPaise(w['fees.collection_month']?.value) })
    cards.push({ key: 'fees.outstanding_total', title: 'Outstanding Fees', val: formatPaise(w['fees.outstanding_total']?.value) })
    cards.push({ key: 'fees.overdue_count', title: 'Overdue Invoices', val: w['fees.overdue_count']?.value })
    cards.push({ key: 'fees.receipts_today', title: 'Receipts Today', val: w['fees.receipts_today']?.value })
  } else if (role === 'librarian') {
    cards.push({ key: 'library.issued_today', title: 'Books Issued Today', val: w['library.issued_today']?.value })
    cards.push({ key: 'library.overdue', title: 'Overdue Loans', val: w['library.overdue']?.value })
    cards.push({ key: 'library.reservations_pending', title: 'Pending Reservations', val: w['library.reservations_pending']?.value })
    cards.push({ key: 'library.fines_outstanding', title: 'Outstanding Fines', val: w['library.fines_outstanding']?.value })
  } else if (role === 'teacher') {
    cards.push({ key: 'my_classes.today_attendance', title: "My Classes' Attendance", val: w['my_classes.today_attendance']?.value != null ? `${w['my_classes.today_attendance'].value}%` : 'N/A' })
    cards.push({ key: 'my_marks.pending_entry', title: 'Sections Awaiting Done', val: w['my_marks.pending_entry']?.value })
    cards.push({ key: 'my_sections.publish_status', title: 'Sections Marked Ready', val: w['my_sections.publish_status']?.value })
    cards.push({ key: 'my_classes.student_count', title: 'Students in My Classes', val: w['my_classes.student_count']?.value })
  }

  const trendData = w['attendance.7day_trend']?.value || []

  return (
    <div className="space-y-6">
      <div className="bg-background p-6 rounded-2xl border border-border shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/30">
            {primaryRole}
          </span>
          <h1 className="text-2xl font-extrabold text-foreground mt-2">Welcome back, {displayName}</h1>
          <p className="text-xs text-muted-foreground mt-1">Read-only overview (cached up to 60s). Click any card to open its module.</p>
        </div>
        {role !== 'librarian' && (role !== 'teacher' || isClassTeacher) && (
          <Link to="/reports" className="px-4 py-2 text-xs font-semibold bg-primary text-white rounded-xl hover:bg-primary/90">
            Open Centralised Reports →
          </Link>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((c) => (
          <WidgetCard key={c.key} title={c.title} value={c.val} trend={w[c.key]?.trend} link={w[c.key]?.link} />
        ))}
      </div>

      {trendData.length > 0 && (
        <div className="bg-background p-5 rounded-2xl border border-border shadow-xs">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-foreground">7-Day Attendance Trend (%)</h2>
            <Link to="/attendance" className="text-xs font-semibold text-primary">Open Attendance →</Link>
          </div>
          <div className="h-48 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={trendData}>
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="pct" fill="#4f46e5" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {(w['notices.latest'] || w['events.upcoming'] || w['activity.latest']) && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {w['notices.latest'] && (
            <div className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-xs font-bold text-foreground uppercase">Latest Notices</span>
                <Link to={w['notices.latest'].link} className="text-xs font-semibold text-primary">Open →</Link>
              </div>
              {w['notices.latest'].value.length === 0 ? <p className="text-xs text-muted-foreground">No notices.</p> : w['notices.latest'].value.map((n) => <div key={n.id} className="text-xs text-foreground truncate">• {n.title}</div>)}
            </div>
          )}
          {w['events.upcoming'] && (
            <div className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-xs font-bold text-foreground uppercase">Upcoming Events</span>
                <Link to={w['events.upcoming'].link} className="text-xs font-semibold text-primary">Open →</Link>
              </div>
              {w['events.upcoming'].value.length === 0 ? <p className="text-xs text-muted-foreground">No upcoming events.</p> : w['events.upcoming'].value.map((ev) => <div key={ev.id} className="text-xs text-foreground truncate">• {ev.title}</div>)}
            </div>
          )}
          {w['activity.latest'] && (
            <div className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-xs font-bold text-foreground uppercase">Latest Activity</span>
                <Link to={w['activity.latest'].link} className="text-xs font-semibold text-primary">Open →</Link>
              </div>
              {w['activity.latest'].value.length === 0 ? <p className="text-xs text-muted-foreground">No recent activity.</p> : w['activity.latest'].value.map((a) => <div key={a.id} className="text-xs text-muted-foreground truncate">• {a.description}</div>)}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default OverviewPage
