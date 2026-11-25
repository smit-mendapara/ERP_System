import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import reportsApi from '../api/reportsApi'

export default function ReportsIndexPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['reports-index'],
    queryFn: reportsApi.getIndex,
  })

  if (isLoading) return <div className="p-6 text-xs text-slate-500">Loading reports index...</div>
  if (isError || !data) return <div className="p-6 text-xs text-rose-600">Unable to load reports index.</div>

  return (
    <div className="space-y-8">
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
        <h1 className="text-2xl font-extrabold text-slate-900">Centralised Reports</h1>
        <p className="text-xs text-slate-500 mt-1">
          Cross-module analytics and direct links to existing module reports
        </p>
      </div>

      <div className="space-y-3">
        <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">Cross-Module Reports</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {(data.cross_module || []).map((rep) => (
            <div key={rep.key} className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-900">{rep.title}</h3>
                  {rep.sensitive && (
                    <span className="px-2 py-0.5 text-[10px] font-bold uppercase rounded-full bg-rose-100 text-rose-700 border border-rose-200">
                      Sensitive
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-500 mt-1">{rep.description}</p>
              </div>
              <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                <span className="text-[11px] text-slate-400 uppercase">Exports: {(rep.exports || []).join(', ')}</span>
                <Link to={rep.path} className="px-3 py-1.5 text-xs font-semibold bg-indigo-600 text-white rounded-lg hover:bg-indigo-700">
                  Open
                </Link>
              </div>
            </div>
          ))}
        </div>
      </div>

      {(data.existing_modules || []).length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">Module Reports (Link-Out)</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {data.existing_modules.map((mod) => (
              <div key={mod.key} className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between gap-4">
                <div>
                  <span className="text-[10px] font-bold uppercase text-indigo-600">{mod.category}</span>
                  <h3 className="text-sm font-bold text-slate-900 mt-1">{mod.title}</h3>
                  <p className="text-xs text-slate-500 mt-1">{mod.description}</p>
                </div>
                <div className="flex justify-end pt-2 border-t border-slate-100">
                  <Link to={mod.path} className="px-3 py-1.5 text-xs font-semibold bg-slate-100 text-slate-800 rounded-lg hover:bg-slate-200">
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
