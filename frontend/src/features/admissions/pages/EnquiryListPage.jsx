import React, { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { admissionsApi } from '../api/admissionsApi'
import { academicsApi } from '../../academics/api/academicsApi'
import Badge from '../../../components/ui/Badge'
import EnquiryModal from '../components/EnquiryModal'

function getStatusBadgeVariant(status) {
  switch (status) {
    case 'NEW':
      return 'primary'
    case 'CONTACTED':
      return 'default'
    case 'FOLLOW_UP_REQUIRED':
      return 'warning'
    case 'APPLICATION_SUBMITTED':
      return 'success'
    case 'CLOSED':
      return 'danger'
    default:
      return 'default'
  }
}

export function EnquiryListPage() {
  const navigate = useNavigate()
  const [enquiries, setEnquiries] = useState([])
  const [totalCount, setTotalCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)

  const [academicYears, setAcademicYears] = useState([])
  const [classGrades, setClassGrades] = useState([])

  const [filters, setFilters] = useState({
    search: '',
    academic_year: '',
    requested_class: '',
    status: '',
    enquiry_source: '',
    date_from: '',
    date_to: '',
    page: 1,
  })

  const [isModalOpen, setIsModalOpen] = useState(false)
  const [selectedEnquiry, setSelectedEnquiry] = useState(null)
  const [convertingId, setConvertingId] = useState(null)
  const [copiedPublicUrl, setCopiedPublicUrl] = useState(false)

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

  const fetchEnquiries = useCallback(async () => {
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
      if (filters.enquiry_source) params.enquiry_source = filters.enquiry_source
      if (filters.date_from) params.date_from = filters.date_from
      if (filters.date_to) params.date_to = filters.date_to

      const data = await admissionsApi.getEnquiries(params)
      setEnquiries(data.results || data || [])
      setTotalCount(data.count || (data.results ? data.results.length : 0))
    } catch (err) {
      console.error('Failed to load enquiries:', err)
      setEnquiries([])
      setTotalCount(0)
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchEnquiries()
    }, 250)
    return () => clearTimeout(timer)
  }, [fetchEnquiries])

  const handleFilterChange = (field, val) => {
    setFilters((prev) => ({ ...prev, [field]: val, page: 1 }))
  }

  const handleResetFilters = () => {
    setFilters({
      search: '',
      academic_year: '',
      requested_class: '',
      status: '',
      enquiry_source: '',
      date_from: '',
      date_to: '',
      page: 1,
    })
  }

  const handleConvertToApplication = async (enquiry) => {
    if (!window.confirm(`Convert enquiry ${enquiry.enquiry_number} (${enquiry.student_name}) into a draft application?`)) {
      return
    }
    setConvertingId(enquiry.id)
    try {
      const application = await admissionsApi.convertToApplication(enquiry.id)
      navigate(`/admissions/applications/${application.id}`)
    } catch (err) {
      console.error('Conversion failed:', err)
      alert('Failed to convert enquiry to application. Please try again.')
    } finally {
      setConvertingId(null)
    }
  }

  const handleDeleteEnquiry = async (id) => {
    if (!window.confirm('Are you sure you want to delete this enquiry?')) return
    try {
      await admissionsApi.deleteEnquiry(id)
      fetchEnquiries()
    } catch (err) {
      console.error('Delete failed:', err)
      alert('Failed to delete enquiry.')
    }
  }

  const handleExportCsv = async () => {
    setExporting(true)
    try {
      const params = {}
      if (filters.search?.trim()) params.search = filters.search.trim()
      if (filters.academic_year) params.academic_year = filters.academic_year
      if (filters.requested_class) params.requested_class = filters.requested_class
      if (filters.status) params.status = filters.status
      if (filters.enquiry_source) params.enquiry_source = filters.enquiry_source
      if (filters.date_from) params.date_from = filters.date_from
      if (filters.date_to) params.date_to = filters.date_to

      await admissionsApi.exportEnquiriesCsv(params)
    } catch (err) {
      console.error('CSV export failed:', err)
      alert('Failed to export enquiries CSV.')
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Admission Enquiries
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Log, track, follow up, and convert prospective student inquiries into admission applications.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => {
              navigator.clipboard.writeText(`${window.location.origin}/admissions/enquiry`)
              setCopiedPublicUrl(true)
              setTimeout(() => setCopiedPublicUrl(false), 2000)
            }}
            className="inline-flex items-center px-3 py-2 border border-indigo-200 rounded-lg text-sm font-medium bg-indigo-50 text-indigo-700 hover:bg-indigo-100 shadow-2xs transition cursor-pointer"
            title="Copy shareable link for parents to submit enquiries online"
          >
            <svg className="w-4 h-4 mr-1.5 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
            </svg>
            {copiedPublicUrl ? 'Copied Public Link!' : 'Share Public Form'}
          </button>
          <button
            type="button"
            onClick={handleExportCsv}
            disabled={exporting || loading}
            className="inline-flex items-center px-3.5 py-2 border border-slate-300 rounded-lg text-sm font-medium bg-white text-slate-700 hover:bg-slate-50 shadow-2xs transition cursor-pointer disabled:opacity-50"
          >
            {exporting ? 'Exporting...' : 'Export CSV'}
          </button>
          <button
            type="button"
            onClick={() => {
              setSelectedEnquiry(null)
              setIsModalOpen(true)
            }}
            className="inline-flex items-center px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 shadow-xs transition cursor-pointer"
          >
            + New Enquiry
          </button>
        </div>
      </div>

      {/* Filter Card */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Search</label>
            <input
              type="text"
              value={filters.search}
              onChange={(e) => handleFilterChange('search', e.target.value)}
              placeholder="Student, Parent, Phone, No..."
              className="w-full px-3 py-1.5 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Academic Year</label>
            <select
              value={filters.academic_year}
              onChange={(e) => handleFilterChange('academic_year', e.target.value)}
              className="w-full px-3 py-1.5 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            >
              <option value="">All Academic Years</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Target Class</label>
            <select
              value={filters.requested_class}
              onChange={(e) => handleFilterChange('requested_class', e.target.value)}
              className="w-full px-3 py-1.5 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            >
              <option value="">All Classes</option>
              {classGrades.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
            <select
              value={filters.status}
              onChange={(e) => handleFilterChange('status', e.target.value)}
              className="w-full px-3 py-1.5 text-sm bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:ring-2 focus:ring-indigo-500 focus:outline-hidden"
            >
              <option value="">All Statuses</option>
              <option value="NEW">New</option>
              <option value="CONTACTED">Contacted</option>
              <option value="FOLLOW_UP_REQUIRED">Follow-up Required</option>
              <option value="APPLICATION_SUBMITTED">Application Submitted</option>
              <option value="CLOSED">Closed</option>
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100">
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500">Source:</span>
            <select
              value={filters.enquiry_source}
              onChange={(e) => handleFilterChange('enquiry_source', e.target.value)}
              className="px-2.5 py-1 text-xs bg-slate-50 border border-slate-300 rounded-lg focus:outline-hidden"
            >
              <option value="">All Sources</option>
              <option value="WALK_IN">Walk-in</option>
              <option value="PHONE">Phone Call</option>
              <option value="WEBSITE">Website Form</option>
              <option value="REFERRAL">Referral</option>
              <option value="OTHER">Other</option>
            </select>
          </div>

          <button
            type="button"
            onClick={handleResetFilters}
            className="text-xs text-slate-600 hover:text-indigo-600 font-medium transition cursor-pointer"
          >
            Reset Filters
          </button>
        </div>
      </div>

      {/* Table Card */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading enquiries...</div>
        ) : enquiries.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-500">
            No admission enquiries match the current filter criteria.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-700">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">Enquiry No</th>
                  <th className="py-3 px-4">Student Name</th>
                  <th className="py-3 px-4">Parent & Contact</th>
                  <th className="py-3 px-4">Target Class & Year</th>
                  <th className="py-3 px-4">Source</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Follow-up</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {enquiries.map((enq) => (
                  <tr key={enq.id} className="hover:bg-slate-50/70 transition">
                    <td className="py-3 px-4 font-mono font-medium text-xs text-indigo-700 whitespace-nowrap">
                      {enq.enquiry_number}
                    </td>
                    <td className="py-3 px-4 font-semibold text-slate-900">
                      {enq.student_name}
                    </td>
                    <td className="py-3 px-4 text-xs">
                      <span className="font-medium text-slate-900 block">{enq.parent_name}</span>
                      <span className="text-slate-500 block">{enq.contact_number}</span>
                    </td>
                    <td className="py-3 px-4 text-xs">
                      <span className="font-medium text-slate-800 block">{enq.requested_class_name}</span>
                      <span className="text-slate-500 block text-[11px]">{enq.academic_year_name}</span>
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-600 whitespace-nowrap">
                      {enq.source_display || enq.enquiry_source}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <Badge variant={getStatusBadgeVariant(enq.status)}>
                        {enq.status_display || enq.status}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-500 whitespace-nowrap">
                      {enq.follow_up_date || '—'}
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap text-xs space-x-2">
                      {enq.status !== 'APPLICATION_SUBMITTED' && enq.status !== 'CLOSED' && (
                        <button
                          type="button"
                          onClick={() => handleConvertToApplication(enq)}
                          disabled={convertingId === enq.id}
                          className="px-2.5 py-1 text-xs font-semibold text-emerald-700 bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 rounded-md transition cursor-pointer"
                        >
                          {convertingId === enq.id ? 'Converting...' : 'Convert'}
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedEnquiry(enq)
                          setIsModalOpen(true)
                        }}
                        className="px-2.5 py-1 text-xs font-medium text-indigo-700 bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 rounded-md transition cursor-pointer"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteEnquiry(enq.id)}
                        className="px-2.5 py-1 text-xs font-medium text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 rounded-md transition cursor-pointer"
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Enquiry Modal */}
      <EnquiryModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        enquiry={selectedEnquiry}
        academicYears={academicYears}
        classGrades={classGrades}
        onSaved={fetchEnquiries}
      />
    </div>
  )
}

export default EnquiryListPage
