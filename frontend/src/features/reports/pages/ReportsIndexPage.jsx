import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import reportsApi from '../api/reportsApi'

export default function ReportsIndexPage() {
  const { user, roles, logout } = useAuth()
  const isTeacher = roles.includes('Teacher')
  const isClassTeacher = Boolean(user?.is_class_teacher)
  const isSchoolAdmin = roles.includes('School Admin') || roles.includes('Admin')
  const isPrincipal = roles.includes('Principal')

  const { data, isLoading, isError } = useQuery({
    queryKey: ['reports-index'],
    queryFn: reportsApi.getIndex,
    enabled: !(isTeacher && !isClassTeacher && !isSchoolAdmin && !isPrincipal),
  })

  if (isTeacher && !isClassTeacher && !isSchoolAdmin && !isPrincipal) {
    return (
      <div className="max-w-xl mx-auto mt-12 p-8 bg-background border border-border rounded-2xl shadow-sm text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-amber-500/10 text-amber-600 flex items-center justify-center mx-auto text-xl font-bold">
          ⚠️
        </div>
        <h2 className="text-lg font-bold text-foreground">Access Restricted</h2>
        <p className="text-xs text-muted-foreground leading-relaxed">
          Centralised reports access is restricted. Subject teachers without class teacher assignments do not have access to institutional reports.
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

  if (isLoading) return <div className="p-6 text-xs text-muted-foreground">Loading reports index...</div>
  if (isError || !data) return <div className="p-6 text-xs text-rose-600">Unable to load reports index.</div>

  return (
    <div className="space-y-8">
      <div className="bg-background p-6 rounded-2xl border border-border shadow-xs">
        <h1 className="text-2xl font-extrabold text-foreground">Centralised Reports</h1>
        <p className="text-xs text-muted-foreground mt-1">
          Cross-module analytics and direct links to existing module reports
        </p>
      </div>

      <div className="space-y-3">
        <h2 className="text-sm font-bold text-foreground uppercase tracking-wider">Cross-Module Reports</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {(data.cross_module || []).map((rep) => (
            <div key={rep.key} className="bg-background p-5 rounded-2xl border border-border shadow-xs flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-foreground">{rep.title}</h3>
                  {rep.sensitive && (
                    <span className="px-2 py-0.5 text-[10px] font-bold uppercase rounded-full bg-rose-100 text-rose-700 border border-rose-200">
                      Sensitive
                    </span>
                  )}
                </div>
                <p className="text-xs text-muted-foreground mt-1">{rep.description}</p>
              </div>
              <div className="flex items-center justify-between pt-2 border-t border-border">
                <span className="text-[11px] text-muted-foreground uppercase">Exports: {(rep.exports || []).join(', ')}</span>
                <Link to={rep.path} className="px-3 py-1.5 text-xs font-semibold bg-primary text-white rounded-lg hover:bg-primary/90">
                  Open
                </Link>
              </div>
            </div>
          ))}
        </div>
      </div>

      {(data.existing_modules || []).length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-foreground uppercase tracking-wider">Module Reports (Link-Out)</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {data.existing_modules.map((mod) => (
              <div key={mod.key} className="bg-background p-5 rounded-2xl border border-border shadow-xs flex flex-col justify-between gap-4">
                <div>
                  <span className="text-[10px] font-bold uppercase text-primary">{mod.category}</span>
                  <h3 className="text-sm font-bold text-foreground mt-1">{mod.title}</h3>
                  <p className="text-xs text-muted-foreground mt-1">{mod.description}</p>
                </div>
                <div className="flex justify-end pt-2 border-t border-border">
                  <Link to={mod.path} className="px-3 py-1.5 text-xs font-semibold bg-muted text-foreground rounded-lg hover:bg-muted">
                    Open Module →
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
