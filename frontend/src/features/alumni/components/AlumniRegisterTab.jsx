import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { alumniApi } from '../api/alumniApi'
import Badge from '@/components/ui/AppBadge'
import AppPagination from '@/components/ui/AppPagination'
import PromoteStudentsModal from './PromoteStudentsModal'
import AlumniDetailModal from './AlumniDetailModal'
import showToast from '@/utils/toast'

import AppSelect from '@/components/ui/AppSelect'
export default function AlumniRegisterTab({ batches = [], isPrincipal = false, onBatchesChanged }) {
  const [batchFilter, setBatchFilter] = useState('')
  const [cityFilter, setCityFilter] = useState('')
  const [countryFilter, setCountryFilter] = useState('')
  const [occupationFilter, setOccupationFilter] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const [selectedAlumniId, setSelectedAlumniId] = useState(null)
  const [promoteModalOpen, setPromoteModalOpen] = useState(false)
  const [unpromotingId, setUnpromotingId] = useState(null)
  const [unpromoteConfirmId, setUnpromoteConfirmId] = useState(null)

  const { data: alumniData, isLoading, refetch } = useQuery({
    queryKey: ['alumni-register', batchFilter, cityFilter, countryFilter, occupationFilter, search, page],
    queryFn: () =>
      alumniApi.getAlumniList({
        batch: batchFilter || undefined,
        city: cityFilter || undefined,
        country: countryFilter || undefined,
        occupation: occupationFilter || undefined,
        search: search || undefined,
        page,
      }),
  })

  const alumniList = alumniData?.results || (Array.isArray(alumniData) ? alumniData : [])
  const totalCount = alumniData?.count ?? alumniList.length
  const totalPages = Math.ceil(totalCount / 20) || 1

  const handleExportCSV = () => {
    const params = new URLSearchParams()
    if (batchFilter) params.append('batch', batchFilter)
    if (cityFilter) params.append('city', cityFilter)
    if (countryFilter) params.append('country', countryFilter)
    if (occupationFilter) params.append('occupation', occupationFilter)
    if (search) params.append('search', search)

    const url = `${alumniApi.exportCsvUrl()}?${params.toString()}`
    window.open(url, '_blank')
  }

  const handleUnpromote = async (profileId) => {
    try {
      setUnpromotingId(profileId)
      await alumniApi.unpromoteAlumni(profileId)
      setUnpromoteConfirmId(null)
      showToast.success('Alumni record un-promoted successfully.')
      refetch()
      if (onBatchesChanged) onBatchesChanged()
    } catch (err) {
      showToast.error(err.response?.data?.detail || err.message || 'Failed to un-promote alumni.')
    } finally {
      setUnpromotingId(null)
    }
  }

  return (
    <div className="space-y-4">
      {/* Action Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold text-foreground">Alumni Directory & Register</h3>
          <p className="text-xs text-muted-foreground">Official registry of graduated students and cohorts.</p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            type="button"
            onClick={handleExportCSV}
            className="inline-flex items-center px-3.5 py-2 border border-border text-foreground bg-background font-semibold text-xs rounded-xl hover:bg-muted/50 shadow-xs transition"
          >
            <svg className="w-4 h-4 mr-1.5 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Export CSV
          </button>

          {!isPrincipal && (
            <button
              type="button"
              onClick={() => setPromoteModalOpen(true)}
              className="inline-flex items-center px-4 py-2 bg-primary text-white font-semibold text-xs rounded-xl hover:bg-primary/90 shadow-xs transition"
            >
              <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
              </svg>
              Promote Left Students
            </button>
          )}
        </div>
      </div>

      {/* Filter Bar */}
      <div className="bg-muted/50 p-3.5 rounded-xl border border-border/80 grid grid-cols-1 sm:grid-cols-5 gap-3 text-xs">
        <div>
          <label className="block font-semibold text-muted-foreground mb-1">Batch Cohort</label>
          <AppSelect
            value={batchFilter}
            onChange={(e) => {
              setBatchFilter(e.target.value)
              setPage(1)
            }}
            className="w-full rounded-lg border-border text-xs focus:border-primary focus:ring-ring"
          >
            <option value="">All Batches</option>
            {batches.map((b) => (
              <option key={b.id} value={b.id}>{b.name}</option>
            ))}
          </AppSelect>
        </div>

        <div>
          <label className="block font-semibold text-muted-foreground mb-1">Current City</label>
          <input
            type="text"
            placeholder="e.g. Mumbai"
            value={cityFilter}
            onChange={(e) => {
              setCityFilter(e.target.value)
              setPage(1)
            }}
            className="w-full rounded-lg border-border text-xs focus:border-primary focus:ring-ring"
          />
        </div>

        <div>
          <label className="block font-semibold text-muted-foreground mb-1">Current Country</label>
          <input
            type="text"
            placeholder="e.g. India"
            value={countryFilter}
            onChange={(e) => {
              setCountryFilter(e.target.value)
              setPage(1)
            }}
            className="w-full rounded-lg border-border text-xs focus:border-primary focus:ring-ring"
          />
        </div>

        <div>
          <label className="block font-semibold text-muted-foreground mb-1">Occupation / Employer</label>
          <input
            type="text"
            placeholder="e.g. Google"
            value={occupationFilter}
            onChange={(e) => {
              setOccupationFilter(e.target.value)
              setPage(1)
            }}
            className="w-full rounded-lg border-border text-xs focus:border-primary focus:ring-ring"
          />
        </div>

        <div>
          <label className="block font-semibold text-muted-foreground mb-1">Search Keyword</label>
          <input
            type="text"
            placeholder="Name or Admission..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="w-full rounded-lg border-border text-xs focus:border-primary focus:ring-ring"
          />
        </div>
      </div>

      {/* Table Listing */}
      <div className="bg-background rounded-xl border border-border overflow-hidden shadow-xs">
        {isLoading ? (
          <div className="p-12 text-center text-muted-foreground text-sm">Loading alumni register...</div>
        ) : alumniList.length === 0 ? (
          <div className="p-12 text-center text-muted-foreground text-sm">
            No alumni records match the selected filters.
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-muted/50 text-foreground">
                <tr>
                  <th className="px-4 py-3 text-left font-semibold">Alumnus</th>
                  <th className="px-4 py-3 text-left font-semibold">Admission No</th>
                  <th className="px-4 py-3 text-left font-semibold">Cohort Batch</th>
                  <th className="px-4 py-3 text-left font-semibold">Location</th>
                  <th className="px-4 py-3 text-left font-semibold">Current Career</th>
                  <th className="px-4 py-3 text-left font-semibold">Higher Education</th>
                  <th className="px-4 py-3 text-left font-semibold">Status / Privacy</th>
                  <th className="px-4 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-background">
                {alumniList.map((a) => (
                  <tr key={a.id} className="hover:bg-muted/50 transition">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2.5">
                        <div className="w-8 h-8 rounded-full bg-primary/10 text-primary flex items-center justify-center font-bold text-xs overflow-hidden border border-primary/30 shrink-0">
                          {a.photo_url ? (
                            <img src={a.photo_url} alt="" className="w-full h-full object-cover" />
                          ) : (
                            a.student_name?.charAt(0) || 'A'
                          )}
                        </div>
                        <div>
                          <div className="font-semibold text-foreground">{a.student_name}</div>
                          <div className="text-[11px] text-muted-foreground">{a.contact_email || 'No email'}</div>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono text-muted-foreground">{a.admission_number}</td>
                    <td className="px-4 py-3 font-medium text-foreground">{a.batch_name}</td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {[a.current_city, a.current_country].filter(Boolean).join(', ') || 'N/A'}
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {a.occupation_title || a.occupation_organisation ? (
                        <div>
                          <span className="font-medium text-foreground">{a.occupation_title}</span>
                          {a.occupation_organisation && (
                            <span className="text-[11px] text-muted-foreground block">{a.occupation_organisation}</span>
                          )}
                        </div>
                      ) : (
                        'N/A'
                      )}
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {a.higher_education_institution ? (
                        <div>
                          <span className="font-medium text-foreground">{a.higher_education_institution}</span>
                          {a.higher_education_degree && (
                            <span className="text-[11px] text-muted-foreground block">{a.higher_education_degree}</span>
                          )}
                        </div>
                      ) : (
                        'N/A'
                      )}
                    </td>
                    <td className="px-4 py-3 space-y-1">
                      {a.do_not_contact ? (
                        <Badge variant="danger">Do Not Contact</Badge>
                      ) : (
                        <Badge variant="success">Active</Badge>
                      )}
                      {a.hide_from_directory && (
                        <div><Badge variant="warning">Hidden</Badge></div>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right space-x-1.5 whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => setSelectedAlumniId(a.id)}
                        className="px-2.5 py-1 text-xs font-semibold text-primary hover:text-primary bg-primary/10 hover:bg-primary/15 rounded-lg transition"
                      >
                        {isPrincipal ? 'View Profile' : 'View / Edit'}
                      </button>

                      {!isPrincipal && (
                        <>
                          {unpromoteConfirmId === a.id ? (
                            <span className="inline-flex items-center gap-1">
                              <button
                                type="button"
                                disabled={unpromotingId === a.id}
                                onClick={() => handleUnpromote(a.id)}
                                className="px-2 py-0.5 text-[11px] font-bold text-white bg-rose-600 hover:bg-rose-700 rounded transition"
                              >
                                {unpromotingId === a.id ? '...' : 'Confirm'}
                              </button>
                              <button
                                type="button"
                                onClick={() => setUnpromoteConfirmId(null)}
                                className="px-2 py-0.5 text-[11px] text-muted-foreground hover:bg-muted rounded transition"
                              >
                                Cancel
                              </button>
                            </span>
                          ) : (
                            <button
                              type="button"
                              onClick={() => setUnpromoteConfirmId(a.id)}
                              className="px-2.5 py-1 text-xs font-semibold text-rose-600 hover:text-rose-800 bg-rose-50 hover:bg-rose-100 rounded-lg transition"
                              title="Delete alumni profile; student record stays Left"
                            >
                              Un-promote
                            </button>
                          )}
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <AppPagination
            page={page}
            totalPages={totalPages}
            totalCount={totalCount}
            onPageChange={setPage}
          />
        </>
      )}
      </div>

      {/* Modals */}
      <PromoteStudentsModal
        isOpen={promoteModalOpen}
        onClose={() => setPromoteModalOpen(false)}
        batches={batches}
        onSuccess={() => {
          refetch()
          if (onBatchesChanged) onBatchesChanged()
        }}
      />

      <AlumniDetailModal
        alumniId={selectedAlumniId}
        isOpen={Boolean(selectedAlumniId)}
        onClose={() => setSelectedAlumniId(null)}
        batches={batches}
        isPrincipal={isPrincipal}
        onUpdated={() => {
          refetch()
          if (onBatchesChanged) onBatchesChanged()
        }}
      />
    </div>
  )
}
