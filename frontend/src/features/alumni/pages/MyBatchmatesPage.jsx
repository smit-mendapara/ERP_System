import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { alumniApi } from '../api/alumniApi'

export default function MyBatchmatesPage() {
  const [search, setSearch] = useState('')

  const { data: batchmates = [], isLoading } = useQuery({
    queryKey: ['portal-alumni-batchmates', search],
    queryFn: () => alumniApi.getPortalBatchmates({ search: search || undefined }),
  })

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">My Batchmates</h1>
          <p className="text-sm text-slate-500 mt-1">
            Connect and discover where your classmates from your graduating cohort are today.
          </p>
        </div>

        <div className="w-full sm:w-72">
          <input
            type="text"
            placeholder="Search batchmates by name, city..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-xl border-slate-300 text-xs shadow-xs focus:border-indigo-500 focus:ring-indigo-500"
          />
        </div>
      </div>

      {/* Directory Grid */}
      {isLoading ? (
        <div className="p-16 text-center text-slate-400 text-sm">Loading batchmates...</div>
      ) : batchmates.length === 0 ? (
        <div className="bg-white p-12 text-center rounded-2xl border border-slate-200 shadow-xs space-y-2">
          <div className="text-slate-400 font-semibold text-base">No batchmates found</div>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            Either no peers have registered yet, or they have opted to keep their directory profiles private.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {batchmates.map((b) => (
            <div
              key={b.id}
              className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-xs hover:shadow-md transition flex flex-col justify-between space-y-4"
            >
              <div className="space-y-3">
                {/* Header: Photo & Name */}
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded-full bg-indigo-50 text-indigo-700 flex items-center justify-center font-bold text-lg overflow-hidden border border-indigo-200 shrink-0">
                    {b.photo_url ? (
                      <img src={b.photo_url} alt="" className="w-full h-full object-cover" />
                    ) : (
                      b.full_name?.charAt(0) || 'B'
                    )}
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-900 text-sm">{b.full_name}</h3>
                    <div className="text-xs text-indigo-600 font-medium">{b.batch_name}</div>
                  </div>
                </div>

                {/* Details (Only non-empty attributes rendered) */}
                <div className="space-y-1.5 text-xs text-slate-600">
                  {(b.occupation_title || b.occupation_organisation) && (
                    <div className="flex items-start gap-1.5">
                      <span className="text-slate-400 shrink-0">💼</span>
                      <span>
                        <span className="font-medium text-slate-800">{b.occupation_title}</span>
                        {b.occupation_organisation && ` at ${b.occupation_organisation}`}
                      </span>
                    </div>
                  )}

                  {(b.higher_education_institution || b.higher_education_degree) && (
                    <div className="flex items-start gap-1.5">
                      <span className="text-slate-400 shrink-0">🎓</span>
                      <span>
                        <span className="font-medium text-slate-800">{b.higher_education_degree}</span>
                        {b.higher_education_institution && ` · ${b.higher_education_institution}`}
                      </span>
                    </div>
                  )}

                  {(b.current_city || b.current_country) && (
                    <div className="flex items-start gap-1.5">
                      <span className="text-slate-400 shrink-0">📍</span>
                      <span>{[b.current_city, b.current_country].filter(Boolean).join(', ')}</span>
                    </div>
                  )}

                  {b.bio && (
                    <div className="pt-2 text-[11px] text-slate-500 line-clamp-3 italic">
                      &quot;{b.bio}&quot;
                    </div>
                  )}
                </div>
              </div>

              {/* Social / Contact Links Footer */}
              <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center gap-3 text-xs">
                {b.linkedin_url && (
                  <a
                    href={b.linkedin_url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-semibold text-indigo-600 hover:text-indigo-800 inline-flex items-center gap-1"
                  >
                    LinkedIn ↗
                  </a>
                )}
                {b.personal_website && (
                  <a
                    href={b.personal_website}
                    target="_blank"
                    rel="noreferrer"
                    className="font-semibold text-slate-600 hover:text-slate-800 inline-flex items-center gap-1"
                  >
                    Website ↗
                  </a>
                )}
                {b.contact_email && (
                  <a
                    href={`mailto:${b.contact_email}`}
                    className="text-slate-500 hover:text-slate-700"
                    title={b.contact_email}
                  >
                    ✉ Email
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
