import { useQuery } from '@tanstack/react-query'
import { alumniApi } from '../api/alumniApi'

export default function AlumniReportsTab() {
  const { data: reports, isLoading } = useQuery({
    queryKey: ['alumni-reports'],
    queryFn: () => alumniApi.getReports(),
  })

  if (isLoading) {
    return <div className="p-12 text-center text-slate-400 text-sm">Loading alumni analytics...</div>
  }

  if (!reports) {
    return <div className="p-12 text-center text-slate-400 text-sm">No report data available.</div>
  }

  return (
    <div className="space-y-6">
      {/* Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
          <div className="text-xs font-bold text-slate-400 uppercase tracking-wider">Total Alumni</div>
          <div className="text-3xl font-extrabold text-slate-900 mt-2">{reports.total_alumni}</div>
          <div className="text-xs text-slate-500 mt-1">Formally registered alumni</div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
          <div className="text-xs font-bold text-slate-400 uppercase tracking-wider">Passing-Out Batches</div>
          <div className="text-3xl font-extrabold text-indigo-600 mt-2">{reports.total_batches}</div>
          <div className="text-xs text-slate-500 mt-1">Active and graduated cohorts</div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
          <div className="text-xs font-bold text-slate-400 uppercase tracking-wider">Global Reach</div>
          <div className="text-3xl font-extrabold text-emerald-600 mt-2">{reports.top_countries?.length || 0}</div>
          <div className="text-xs text-slate-500 mt-1">Countries with alumni residence</div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
          <div className="text-xs font-bold text-slate-400 uppercase tracking-wider">Top Institutions</div>
          <div className="text-3xl font-extrabold text-amber-600 mt-2">{reports.top_institutions?.length || 0}</div>
          <div className="text-xs text-slate-500 mt-1">Higher-education campuses</div>
        </div>
      </div>

      {/* Cohort Breakdown & Geographic Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Cohort Breakdown */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
          <h4 className="text-sm font-bold text-slate-900 mb-3">Cohort Alumni Breakdown</h4>
          {reports.batch_counts?.length === 0 ? (
            <p className="text-xs text-slate-400 italic">No batches created yet.</p>
          ) : (
            <div className="space-y-2.5">
              {reports.batch_counts?.map((b) => (
                <div key={b.id} className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">{b.name}</span>
                  <div className="flex items-center gap-2">
                    <div className="w-32 bg-slate-100 rounded-full h-2 overflow-hidden">
                      <div
                        className="bg-indigo-600 h-2 rounded-full"
                        style={{
                          width: `${reports.total_alumni > 0 ? (b.count / reports.total_alumni) * 100 : 0}%`,
                        }}
                      />
                    </div>
                    <span className="font-bold text-slate-900 w-12 text-right">{b.count} alumni</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Geographic Distribution */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
          <h4 className="text-sm font-bold text-slate-900 mb-3">Top Alumni Cities & Countries</h4>
          <div className="grid grid-cols-2 gap-4 text-xs">
            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-2">
                Top Cities
              </span>
              {reports.top_cities?.length === 0 ? (
                <p className="text-slate-400 italic">No city data logged.</p>
              ) : (
                <ul className="space-y-1.5">
                  {reports.top_cities?.map((c) => (
                    <li key={c.current_city} className="flex justify-between text-slate-700">
                      <span>{c.current_city}</span>
                      <span className="font-bold text-slate-900">{c.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-2">
                Top Countries
              </span>
              {reports.top_countries?.length === 0 ? (
                <p className="text-slate-400 italic">No country data logged.</p>
              ) : (
                <ul className="space-y-1.5">
                  {reports.top_countries?.map((c) => (
                    <li key={c.current_country} className="flex justify-between text-slate-700">
                      <span>{c.current_country}</span>
                      <span className="font-bold text-slate-900">{c.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Career & Higher-Ed Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
          <h4 className="text-sm font-bold text-slate-900 mb-3">Top Employers & Organisations</h4>
          {reports.top_occupations?.length === 0 ? (
            <p className="text-xs text-slate-400 italic">No employer data logged yet.</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {reports.top_occupations?.map((o) => (
                <li key={o.occupation_organisation} className="flex justify-between items-center py-1 border-b border-slate-50">
                  <span className="font-medium text-slate-800">{o.occupation_organisation}</span>
                  <span className="px-2 py-0.5 rounded-full bg-slate-100 font-bold text-slate-700">
                    {o.count} alumni
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
          <h4 className="text-sm font-bold text-slate-900 mb-3">Top Higher-Education Institutions</h4>
          {reports.top_institutions?.length === 0 ? (
            <p className="text-xs text-slate-400 italic">No higher-education institutions logged yet.</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {reports.top_institutions?.map((i) => (
                <li key={i.higher_education_institution} className="flex justify-between items-center py-1 border-b border-slate-50">
                  <span className="font-medium text-slate-800">{i.higher_education_institution}</span>
                  <span className="px-2 py-0.5 rounded-full bg-slate-100 font-bold text-slate-700">
                    {i.count} alumni
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Recent Promotions Log */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs">
        <h4 className="text-sm font-bold text-slate-900 mb-3">Recent Promotions Audit Feed</h4>
        {reports.recent_promotions?.length === 0 ? (
          <p className="text-xs text-slate-400 italic">No recent promotions.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-3 py-2 text-left font-semibold">Student Name</th>
                  <th className="px-3 py-2 text-left font-semibold">Admission No</th>
                  <th className="px-3 py-2 text-left font-semibold">Cohort Batch</th>
                  <th className="px-3 py-2 text-left font-semibold">Promoted By</th>
                  <th className="px-3 py-2 text-left font-semibold">Promoted At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reports.recent_promotions?.map((p) => (
                  <tr key={p.id}>
                    <td className="px-3 py-2 font-medium text-slate-900">{p.student_name}</td>
                    <td className="px-3 py-2 font-mono text-slate-600">{p.admission_number}</td>
                    <td className="px-3 py-2 text-slate-800">{p.batch_name}</td>
                    <td className="px-3 py-2 text-slate-500">{p.promoted_by}</td>
                    <td className="px-3 py-2 text-slate-500">{p.promoted_at ? p.promoted_at.slice(0, 16).replace('T', ' ') : 'N/A'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
