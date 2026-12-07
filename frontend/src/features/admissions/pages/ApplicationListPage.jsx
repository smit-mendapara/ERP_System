import React, { useState, useEffect, useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { admissionsApi } from '../api/admissionsApi'
import { academicsApi } from '../../academics/api/academicsApi'
import Badge from '@/components/ui/AppBadge'
import AppPagination from '@/components/ui/AppPagination'
import ApplicationFormModal from '../components/ApplicationFormModal'
import AdmissionConfirmModal from '../components/AdmissionConfirmModal'
import showToast from '@/utils/toast'

import AppSelect from '@/components/ui/AppSelect'
function getStatusBadgeVariant(status) {
  switch (status) {
    case 'DRAFT':
      return 'default'
    case 'SUBMITTED':
      return 'primary'
    case 'UNDER_REVIEW':
    case 'DOCUMENTS_PENDING':
      return 'warning'
    case 'VERIFIED':
    case 'ACCEPTED':
      return 'primary'
    case 'ADMITTED':
      return 'success'
    case 'REJECTED':
      return 'danger'
    case 'WAITLISTED':
    case 'WITHDRAWN':
      return 'warning'
    default:
      return 'default'
  }
}

const STATUS_TABS = [
  { value: '', label: 'All Applications' },
  { value: 'DRAFT', label: 'Drafts' },
  { value: 'SUBMITTED', label: 'Submitted' },
  { value: 'UNDER_REVIEW', label: 'Under Review' },
  { value: 'VERIFIED', label: 'Verified' },
  { value: 'ACCEPTED', label: 'Accepted' },
  { value: 'WAITLISTED', label: 'Waitlisted' },
  { value: 'ADMITTED', label: 'Admitted' },
  { value: 'REJECTED', label: 'Rejected' },
]

export function ApplicationListPage() {
  const navigate = useNavigate()
  const [applications, setApplications] = useState([])
  const [totalCount, setTotalCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)
  const [copiedPublicAppUrl, setCopiedPublicAppUrl] = useState(false)

  const [academicYears, setAcademicYears] = useState([])
  const [classGrades, setClassGrades] = useState([])

  const [filters, setFilters] = useState({
    search: '',
    academic_year: '',
    requested_class: '',
    status: '',
    admission_category: '',
    date_from: '',
    date_to: '',
    page: 1,
  })

  // Modals
  const [isFormModalOpen, setIsFormModalOpen] = useState(false)
  const [confirmApp, setConfirmApp] = useState(null)
  const [isConfirmModalOpen, setIsConfirmModalOpen] = useState(false)

  // Load dropdown metadata
  useEffect(() => {
    const fetchMetadata = async () => {
      try {
        const [yearsData, gradesData] = await Promise.all([
          academicsApi.getAcademicYears(),
          academicsApi.getClassGrades(true),
        ])
        setAcademicYears(yearsData || [])
        setClassGrades(gradesData || [])
      } catch (err) {
        console.error('Failed to load academic dropdowns:', err)
      }
    }
    fetchMetadata()
  }, [])

  const fetchApplications = useCallback(async () => {
    setLoading(true)
    try {
      const params = {
        page: filters.page,
        page_size: 20,
      }
      if (filters.search?.trim()) params.search = filters.search.trim()
      if (filters.academic_year) params.academic_year = filters.academic_year
      if (filters.requested_class) params.requested_class = filters.requested_class
      if (filters.status) params.status = filters.status
      if (filters.admission_category) params.admission_category = filters.admission_category
      if (filters.date_from) params.date_from = filters.date_from
      if (filters.date_to) params.date_to = filters.date_to

      const data = await admissionsApi.getApplications(params)
      setApplications(data.results || data || [])
      setTotalCount(data.count || (data.results ? data.results.length : 0))
    } catch (err) {
      console.error('Failed to load applications:', err)
      setApplications([])
      setTotalCount(0)
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchApplications()
    }, 250)
    return () => clearTimeout(timer)
  }, [fetchApplications])

  const handleFilterChange = (field, val) => {
    setFilters((prev) => ({ ...prev, [field]: val, page: 1 }))
  }

  const handleResetFilters = () => {
    setFilters({
      search: '',
      academic_year: '',
      requested_class: '',
      status: '',
      admission_category: '',
      date_from: '',
      date_to: '',
      page: 1,
    })
  }

  const handleExportCsv = async () => {
    setExporting(true)
    try {
      const params = {}
      if (filters.search?.trim()) params.search = filters.search.trim()
      if (filters.academic_year) params.academic_year = filters.academic_year
      if (filters.requested_class) params.requested_class = filters.requested_class
      if (filters.status) params.status = filters.status
      if (filters.admission_category) params.admission_category = filters.admission_category
      if (filters.date_from) params.date_from = filters.date_from
      if (filters.date_to) params.date_to = filters.date_to

      await admissionsApi.exportApplicationsCsv(params)
      showToast.success('Applications CSV exported.')
    } catch (err) {
      console.error('CSV export failed:', err)
      showToast.error('Failed to export applications CSV.')
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Admission Applications
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Screen applications, verify documents, evaluate assessments, and confirm student admissions.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => {
              navigator.clipboard.writeText(`${window.location.origin}/admissions/apply`)
              setCopiedPublicAppUrl(true)
              setTimeout(() => setCopiedPublicAppUrl(false), 2000)
            }}
            className="inline-flex items-center px-3 py-2 border border-primary/30 rounded-lg text-sm font-medium bg-primary/10 text-primary hover:bg-primary/15 shadow-2xs transition cursor-pointer"
            title="Copy shareable link for parents to submit admission applications online"
          >
            <svg className="w-4 h-4 mr-1.5 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
            </svg>
            {copiedPublicAppUrl ? 'Copied Public Link!' : 'Share Public Form'}
          </button>
          <button
            type="button"
            onClick={handleExportCsv}
            disabled={exporting || loading}
            className="inline-flex items-center px-3.5 py-2 border border-border rounded-lg text-sm font-medium bg-background text-foreground hover:bg-muted/50 shadow-2xs transition cursor-pointer disabled:opacity-50"
          >
            {exporting ? 'Exporting...' : 'Export CSV'}
          </button>
          <button
            type="button"
            onClick={() => setIsFormModalOpen(true)}
            className="inline-flex items-center px-4 py-2 bg-primary text-white rounded-lg text-sm font-medium hover:bg-primary/90 shadow-xs transition cursor-pointer"
          >
            + New Application
          </button>
        </div>
      </div>

      {/* Status Filter Tabs */}
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1 border-b border-border text-xs">
        {STATUS_TABS.map((tab) => (
          <button
            key={tab.value}
            type="button"
            onClick={() => handleFilterChange('status', tab.value)}
            className={`px-3 py-1.5 rounded-lg font-medium whitespace-nowrap transition cursor-pointer ${
              filters.status === tab.value
                ? 'bg-primary text-white shadow-2xs'
                : 'text-muted-foreground hover:bg-muted hover:text-foreground'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Filter Bar */}
      <div className="bg-background rounded-xl border border-border p-4 shadow-xs grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div>
          <label className="block text-xs font-semibold text-muted-foreground mb-1">Search</label>
          <input
            type="text"
            value={filters.search}
            onChange={(e) => handleFilterChange('search', e.target.value)}
            placeholder="Applicant, App No, Parent..."
            className="w-full px-3 py-1.5 text-sm bg-muted/50 border border-border rounded-lg text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-muted-foreground mb-1">Academic Year</label>
          <AppSelect
            value={filters.academic_year}
            onChange={(e) => handleFilterChange('academic_year', e.target.value)}
            className="w-full px-3 py-1.5 text-sm bg-muted/50 border border-border rounded-lg text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
          >
            <option value="">All Academic Years</option>
            {academicYears.map((y) => (
              <option key={y.id} value={y.id}>
                {y.name} {y.is_active ? '(Active)' : ''}
              </option>
            ))}
          </AppSelect>
        </div>

        <div>
          <label className="block text-xs font-semibold text-muted-foreground mb-1">Target Class</label>
          <AppSelect
            value={filters.requested_class}
            onChange={(e) => handleFilterChange('requested_class', e.target.value)}
            className="w-full px-3 py-1.5 text-sm bg-muted/50 border border-border rounded-lg text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
          >
            <option value="">All Classes</option>
            {classGrades.map((g) => (
              <option key={g.id} value={g.id}>
                {g.name}
              </option>
            ))}
          </AppSelect>
        </div>

        <div className="flex items-end justify-between gap-2">
          <div className="w-full">
            <label className="block text-xs font-semibold text-muted-foreground mb-1">Quota / Category</label>
            <AppSelect
              value={filters.admission_category}
              onChange={(e) => handleFilterChange('admission_category', e.target.value)}
              className="w-full px-3 py-1.5 text-sm bg-muted/50 border border-border rounded-lg text-foreground focus:ring-2 focus:ring-ring focus:outline-hidden"
            >
              <option value="">All Categories</option>
              <option value="GENERAL">General</option>
              <option value="RTE">RTE</option>
              <option value="MANAGEMENT">Management Quota</option>
              <option value="SIBLING">Sibling Preference</option>
              <option value="STAFF_CHILD">Staff Ward</option>
            </AppSelect>
          </div>
          <button
            type="button"
            onClick={handleResetFilters}
            className="px-3 py-1.5 text-xs text-muted-foreground hover:text-primary font-medium whitespace-nowrap cursor-pointer transition"
          >
            Reset
          </button>
        </div>
      </div>

      {/* Applications Table Card */}
      <div className="bg-background rounded-xl border border-border overflow-hidden shadow-xs">
        {loading ? (
          <div className="p-8 text-center text-sm text-muted-foreground">Loading applications...</div>
        ) : applications.length === 0 ? (
          <div className="p-12 text-center text-sm text-muted-foreground">
            No admission applications found matching current criteria.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-foreground">
              <thead className="bg-muted/50 text-xs font-semibold uppercase tracking-wider text-muted-foreground border-b border-border">
                <tr>
                  <th className="py-3 px-4">App No</th>
                  <th className="py-3 px-4">Applicant Name</th>
                  <th className="py-3 px-4">Target Class & Year</th>
                  <th className="py-3 px-4">Parent & Contact</th>
                  <th className="py-3 px-4">Category</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Enrolment</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {applications.map((app) => (
                  <tr key={app.id} className="hover:bg-muted/50 transition">
                    <td className="py-3 px-4 font-mono font-medium text-xs text-primary whitespace-nowrap">
                      <Link to={`/admissions/applications/${app.id}`} className="hover:underline">
                        {app.application_number}
                      </Link>
                    </td>
                    <td className="py-3 px-4">
                      <Link to={`/admissions/applications/${app.id}`} className="font-semibold text-foreground hover:text-primary block">
                        {app.applicant_full_name}
                      </Link>
                      <span className="text-[11px] text-muted-foreground block">
                        DOB: {app.date_of_birth} ({app.gender})
                      </span>
                    </td>
                    <td className="py-3 px-4 text-xs">
                      <span className="font-medium text-foreground block">{app.requested_class_name}</span>
                      <span className="text-muted-foreground block text-[11px]">{app.academic_year_name}</span>
                    </td>
                    <td className="py-3 px-4 text-xs">
                      <span className="font-medium text-foreground block">{app.primary_guardian_name}</span>
                      <span className="text-muted-foreground block">{app.primary_guardian_phone}</span>
                    </td>
                    <td className="py-3 px-4 text-xs whitespace-nowrap">
                      <span className="px-2 py-0.5 rounded bg-muted text-foreground text-[11px] border border-border">
                        {app.category_display || app.admission_category}
                      </span>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <Badge variant={getStatusBadgeVariant(app.status)}>
                        {app.status_display || app.status}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 text-xs whitespace-nowrap">
                      {app.status === 'ADMITTED' && app.student_admission_number ? (
                        <span className="font-mono text-primary font-semibold bg-primary/10 px-2 py-0.5 rounded border border-primary/30">
                          {app.student_admission_number}
                        </span>
                      ) : (
                        <span className="text-muted-foreground">—</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap text-xs space-x-2">
                      {(app.status === 'ACCEPTED' || app.status === 'WAITLISTED') && (
                        <button
                          type="button"
                          onClick={() => {
                            setConfirmApp(app)
                            setIsConfirmModalOpen(true)
                          }}
                          className="px-2.5 py-1 text-xs font-semibold text-primary bg-primary/10 hover:bg-primary/15 border border-primary/30 rounded-md transition cursor-pointer"
                        >
                          Confirm Admission
                        </button>
                      )}
                      <Link
                        to={`/admissions/applications/${app.id}`}
                        className="inline-block px-2.5 py-1 text-xs font-medium text-primary bg-primary/10 hover:bg-primary/15 border border-primary/30 rounded-md transition cursor-pointer"
                      >
                        Review Console
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <AppPagination
          page={filters.page}
          totalPages={Math.ceil(totalCount / 20) || 1}
          totalCount={totalCount}
          onPageChange={(newPage) => setFilters((prev) => ({ ...prev, page: newPage }))}
        />
      </div>

      {/* Application Create Modal */}
      <ApplicationFormModal
        isOpen={isFormModalOpen}
        onClose={() => setIsFormModalOpen(false)}
        academicYears={academicYears}
        classGrades={classGrades}
        onSaved={fetchApplications}
      />

      {/* Confirm Admission Modal */}
      {confirmApp && (
        <AdmissionConfirmModal
          isOpen={isConfirmModalOpen}
          onClose={() => {
            setIsConfirmModalOpen(false)
            setConfirmApp(null)
          }}
          application={confirmApp}
          onConfirmed={fetchApplications}
        />
      )}
    </div>
  )
}

export default ApplicationListPage
