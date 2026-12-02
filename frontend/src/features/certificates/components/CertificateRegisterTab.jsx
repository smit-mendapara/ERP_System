import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import { api } from '../../../services/api'
import Badge from '@/components/ui/AppBadge'
import AppPagination from '@/components/ui/AppPagination'
import IssueCertificateModal from './IssueCertificateModal'
import BulkIssueModal from './BulkIssueModal'
import CertificateDetailModal from './CertificateDetailModal'

import AppSelect from '@/components/ui/AppSelect'
export default function CertificateRegisterTab() {
  const [typeFilter, setTypeFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [academicYearFilter, setAcademicYearFilter] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [selectedCertId, setSelectedCertId] = useState(null)
  const [issueModalOpen, setIssueModalOpen] = useState(false)
  const [bulkModalOpen, setBulkModalOpen] = useState(false)

  const { data: types = [] } = useQuery({
    queryKey: ['certificate-types'],
    queryFn: () => certificatesApi.getCertificateTypes(),
  })

  const { data: years = [] } = useQuery({
    queryKey: ['academic-years'],
    queryFn: async () => {
      const res = await api.get('/academics/academic-years/')
      return res.data.results || res.data
    },
  })

  const { data: certResponse, isLoading } = useQuery({
    queryKey: ['certificates-register', typeFilter, statusFilter, academicYearFilter, search, page],
    queryFn: () =>
      certificatesApi.getCertificates({
        type_code: typeFilter || undefined,
        status: statusFilter || undefined,
        academic_year_id: academicYearFilter || undefined,
        search: search || undefined,
        page,
      }),
  })

  const certificates = certResponse?.results || (Array.isArray(certResponse) ? certResponse : [])
  const totalCount = certResponse?.count ?? certificates.length
  const totalPages = Math.ceil(totalCount / 20) || 1

  const handleExportCSV = () => {
    if (certificates.length === 0) return
    const headers = ['Certificate Number', 'Type', 'Student Name', 'Admission No', 'Academic Year', 'Status', 'Issue Date', 'Valid Until', 'Verification Code']
    const rows = certificates.map((c) => [
      c.number,
      c.certificate_type_name,
      c.student_name,
      c.admission_number,
      c.academic_year_name,
      c.status === 'ISSUED' ? (c.is_expired ? 'Expired' : 'Issued') : 'Cancelled',
      c.issued_at ? c.issued_at.slice(0, 10) : '',
      c.valid_until || 'Permanent',
      c.verification_code,
    ])

    const csvContent = [headers, ...rows].map((e) => e.map((val) => `"${val}"`).join(',')).join('\n')
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `Certificate_Register_${new Date().toISOString().slice(0, 10)}.csv`)
    document.body.appendChild(link)
    link.click()
    link.remove()
  }

  return (
    <div className="space-y-4">
      {/* Action Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold text-foreground">Certificate Register</h3>
          <p className="text-sm text-muted-foreground">Official auditable institutional register of issued certificates.</p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            type="button"
            onClick={handleExportCSV}
            className="px-3.5 py-2 text-xs font-semibold text-foreground bg-background border border-border hover:bg-muted/50 rounded-xl transition shadow-2xs flex items-center space-x-1.5"
          >
            <svg className="w-4 h-4 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            <span>Export CSV</span>
          </button>
          <button
            type="button"
            onClick={() => setBulkModalOpen(true)}
            className="px-3.5 py-2 text-xs font-semibold text-primary bg-primary/10 hover:bg-primary/15 rounded-xl transition"
          >
            Bulk Issue
          </button>
          <button
            type="button"
            onClick={() => setIssueModalOpen(true)}
            className="px-4 py-2 text-xs font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl transition shadow-xs flex items-center space-x-1.5"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            <span>Direct Issue</span>
          </button>
        </div>
      </div>

      {/* Filter Row */}
      <div className="bg-background border border-border rounded-2xl p-4 shadow-xs grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div>
          <label className="block text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-1">Search</label>
          <input
            type="text"
            placeholder="Search number, student, admission no..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="w-full px-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
          />
        </div>

        <div>
          <label className="block text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-1">Certificate Type</label>
          <AppSelect
            value={typeFilter}
            onChange={(e) => {
              setTypeFilter(e.target.value)
              setPage(1)
            }}
            className="w-full px-3 py-1.5 text-xs border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
          >
            <option value="">All Certificate Types</option>
            {types.map((t) => (
              <option key={t.id} value={t.code}>
                {t.display_name} ({t.code})
              </option>
            ))}
          </AppSelect>
        </div>

        <div>
          <label className="block text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-1">Status</label>
          <AppSelect
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value)
              setPage(1)
            }}
            className="w-full px-3 py-1.5 text-xs border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
          >
            <option value="">All Statuses</option>
            <option value="ISSUED">Issued & Active</option>
            <option value="CANCELLED">Cancelled</option>
          </AppSelect>
        </div>

        <div>
          <label className="block text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-1">Academic Year</label>
          <AppSelect
            value={academicYearFilter}
            onChange={(e) => {
              setAcademicYearFilter(e.target.value)
              setPage(1)
            }}
            className="w-full px-3 py-1.5 text-xs border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
          >
            <option value="">All Academic Years</option>
            {years.map((y) => (
              <option key={y.id} value={y.id}>
                {y.name}
              </option>
            ))}
          </AppSelect>
        </div>
      </div>

      {/* Register Table */}
      <div className="bg-background border border-border rounded-2xl shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-12 text-center text-xs text-muted-foreground">Loading certificate register...</div>
        ) : certificates.length === 0 ? (
          <div className="py-12 text-center text-xs text-muted-foreground">No certificates match the selected filters.</div>
        ) : (
          <>
            <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-muted/50 border-b border-border text-muted-foreground font-semibold uppercase tracking-wider text-[11px]">
                  <th className="py-3 px-4">Certificate No</th>
                  <th className="py-3 px-4">Type</th>
                  <th className="py-3 px-4">Student</th>
                  <th className="py-3 px-4">Academic Year</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Validity</th>
                  <th className="py-3 px-4">Issue Date</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {certificates.map((cert) => (
                  <tr key={cert.id} className="hover:bg-muted/50 transition">
                    <td className="py-3 px-4">
                      <button
                        type="button"
                        onClick={() => setSelectedCertId(cert.id)}
                        className="font-mono font-bold text-primary hover:text-primary hover:underline"
                      >
                        {cert.number}
                      </button>
                      <div className="text-[10px] text-muted-foreground font-mono">Code: {cert.verification_code}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-semibold text-foreground">{cert.certificate_type_name}</span>
                      <span className="block text-[10px] text-muted-foreground font-mono">{cert.certificate_type_code}</span>
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-semibold text-foreground">{cert.student_name}</div>
                      <div className="text-[11px] text-muted-foreground font-mono">{cert.admission_number}</div>
                    </td>
                    <td className="py-3 px-4 text-muted-foreground">{cert.academic_year_name}</td>
                    <td className="py-3 px-4">
                      <Badge variant={cert.status === 'ISSUED' ? (cert.is_expired ? 'warning' : 'success') : 'danger'}>
                        {cert.status === 'ISSUED' ? (cert.is_expired ? 'Expired' : 'Active') : 'Cancelled'}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 text-muted-foreground">
                      {cert.valid_until ? cert.valid_until : <span className="text-muted-foreground">Permanent</span>}
                    </td>
                    <td className="py-3 px-4 text-muted-foreground">
                      {cert.issued_at ? cert.issued_at.slice(0, 10) : '-'}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2">
                      <button
                        type="button"
                        onClick={() => setSelectedCertId(cert.id)}
                        className="px-2.5 py-1 text-xs font-semibold text-primary bg-primary/10 hover:bg-primary/15 rounded-lg transition"
                      >
                        View & Actions
                      </button>
                      <button
                        type="button"
                        onClick={() => certificatesApi.downloadCertificatePdf(cert.id, cert.number)}
                        className="px-2.5 py-1 text-xs font-semibold text-muted-foreground hover:bg-muted rounded-lg transition"
                        title="Download PDF"
                      >
                        PDF
                      </button>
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
      <IssueCertificateModal
        isOpen={issueModalOpen}
        onClose={() => setIssueModalOpen(false)}
      />

      <BulkIssueModal
        isOpen={bulkModalOpen}
        onClose={() => setBulkModalOpen(false)}
      />

      <CertificateDetailModal
        certificateId={selectedCertId}
        onClose={() => setSelectedCertId(null)}
      />
    </div>
  )
}
