import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { admissionsApi } from '../api/admissionsApi'
import { academicsApi } from '../../academics/api/academicsApi'
import Modal from '@/components/ui/AppModal'
import EnquiryModal from '../components/EnquiryModal'
import ApplicationFormModal from '../components/ApplicationFormModal'
import showToast from '@/utils/toast'

import AppSelect from '@/components/ui/AppSelect'
export function AdmissionDashboardPage() {
  const [dashboardData, setDashboardData] = useState(null)
  const [reportsData, setReportsData] = useState(null)
  const [capacities, setCapacities] = useState([])
  const [academicYears, setAcademicYears] = useState([])
  const [classGrades, setClassGrades] = useState([])
  const [selectedYear, setSelectedYear] = useState('')

  const [loading, setLoading] = useState(true)

  // Modals
  const [isEnquiryModalOpen, setIsEnquiryModalOpen] = useState(false)
  const [isAppModalOpen, setIsAppModalOpen] = useState(false)
  const [isCapacityModalOpen, setIsCapacityModalOpen] = useState(false)
  const [copiedEnquiryUrl, setCopiedEnquiryUrl] = useState(false)
  const [copiedAppUrl, setCopiedAppUrl] = useState(false)
  const [capacityForm, setCapacityForm] = useState({
    academic_year: '',
    class_grade: '',
    max_capacity: 40,
  })
  const [savingCapacity, setSavingCapacity] = useState(false)

  // 1. Initial metadata
  useEffect(() => {
    const fetchMetadata = async () => {
      try {
        const [years, grades] = await Promise.all([
          academicsApi.getAcademicYears(),
          academicsApi.getClassGrades(true),
        ])
        setAcademicYears(years || [])
        setClassGrades(grades || [])
        const activeYear = (years || []).find((y) => y.is_active) || (years || [])[0]
        if (activeYear) {
          setSelectedYear(activeYear.id)
        }
      } catch (err) {
        console.error('Failed to load academic metadata:', err)
      }
    }
    fetchMetadata()
  }, [])

  // 2. Fetch Dashboard & Capacity Data
  useEffect(() => {
    const fetchDashboard = async () => {
      setLoading(true)
      try {
        const params = selectedYear ? { academic_year: selectedYear } : {}
        const [dash, reps, caps] = await Promise.all([
          admissionsApi.getDashboard(params),
          admissionsApi.getReports(params),
          admissionsApi.getClassCapacities(params),
        ])
        setDashboardData(dash)
        setReportsData(reps)
        setCapacities(caps || [])
      } catch (err) {
        console.error('Failed to load admissions dashboard:', err)
      } finally {
        setLoading(false)
      }
    }

    if (selectedYear !== '') {
      fetchDashboard()
    }
  }, [selectedYear])

  const handleSaveCapacity = async (e) => {
    e.preventDefault()
    setSavingCapacity(true)
    try {
      await admissionsApi.setClassCapacity(capacityForm)
      setIsCapacityModalOpen(false)
      showToast.success('Class capacity updated.')
      // Refresh capacities
      const caps = await admissionsApi.getClassCapacities(selectedYear ? { academic_year: selectedYear } : {})
      setCapacities(caps || [])
    } catch (err) {
      console.error('Failed to set class capacity:', err)
      showToast.error('Failed to set capacity.')
    } finally {
      setSavingCapacity(false)
    }
  }

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Admissions Management
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Admission lifecycle dashboard, intake capacities, conversion metrics, and applicant queues.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Year selector */}
          <AppSelect
            value={selectedYear}
            onChange={(e) => setSelectedYear(e.target.value)}
            className="px-3 py-1.5 text-xs bg-background border border-border rounded-lg text-foreground font-medium focus:ring-2 focus:ring-ring focus:outline-hidden"
          >
            {academicYears.map((y) => (
              <option key={y.id} value={y.id}>
                Session: {y.name} {y.is_active ? '(Active)' : ''}
              </option>
            ))}
          </AppSelect>

          <button
            type="button"
            onClick={() => setIsEnquiryModalOpen(true)}
            className="px-3.5 py-1.5 bg-background border border-border text-foreground text-xs font-semibold rounded-lg hover:bg-muted/50 transition cursor-pointer shadow-2xs"
          >
            + New Enquiry
          </button>
          <button
            type="button"
            onClick={() => setIsAppModalOpen(true)}
            className="px-3.5 py-1.5 bg-primary text-white text-xs font-semibold rounded-lg hover:bg-primary/90 transition cursor-pointer shadow-xs"
          >
            + New Application
          </button>
        </div>
      </div>

      {loading && !dashboardData ? (
        <div className="p-12 text-center text-sm text-muted-foreground">Loading admissions dashboard...</div>
      ) : (
        <>
          {/* Public Shareable Admission Links Banner */}
          <div className="bg-gradient-to-r from-indigo-50 via-white to-indigo-50/50 rounded-2xl border border-primary/30 p-5 shadow-xs">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-4">
              <div>
                <div className="flex items-center space-x-2">
                  <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-bold bg-primary text-white uppercase tracking-wider">
                    Public Portals
                  </span>
                  <h2 className="text-base font-bold text-foreground">Shareable Online Admission URLs</h2>
                </div>
                <p className="text-xs text-muted-foreground mt-1">
                  Share these public URLs with prospective parents or embed them on the school website. Submissions work without logging in and appear directly in your dashboard.
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Public Enquiry Link */}
              <div className="bg-background p-4 rounded-xl border border-border/80 shadow-2xs space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-foreground flex items-center space-x-1.5">
                    <svg className="w-4 h-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                    </svg>
                    <span>Public Enquiry Form</span>
                  </span>
                  <a
                    href="/admissions/enquiry"
                    target="_blank"
                    rel="noreferrer"
                    className="text-[11px] font-semibold text-primary hover:text-primary hover:underline flex items-center space-x-1"
                  >
                    <span>Open Form</span>
                    <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                    </svg>
                  </a>
                </div>
                <p className="text-[11px] text-muted-foreground">
                  For initial prospective student inquiries. Generates an instant enquiry reference number for the parent.
                </p>
                <div className="flex items-center gap-2 pt-1">
                  <input
                    type="text"
                    readOnly
                    value={`${window.location.origin}/admissions/enquiry`}
                    className="w-full text-xs font-mono bg-muted/50 text-muted-foreground px-2.5 py-1.5 rounded-lg border border-border select-all"
                  />
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard.writeText(`${window.location.origin}/admissions/enquiry`)
                      setCopiedEnquiryUrl(true)
                      setTimeout(() => setCopiedEnquiryUrl(false), 2000)
                    }}
                    className="shrink-0 px-3 py-1.5 bg-primary/10 hover:bg-primary/15 text-primary text-xs font-semibold rounded-lg transition cursor-pointer"
                  >
                    {copiedEnquiryUrl ? 'Copied!' : 'Copy Link'}
                  </button>
                </div>
              </div>

              {/* Public Application Link */}
              <div className="bg-background p-4 rounded-xl border border-border/80 shadow-2xs space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-foreground flex items-center space-x-1.5">
                    <svg className="w-4 h-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <span>Public Admission Application Form</span>
                  </span>
                  <a
                    href="/admissions/apply"
                    target="_blank"
                    rel="noreferrer"
                    className="text-[11px] font-semibold text-primary hover:text-primary hover:underline flex items-center space-x-1"
                  >
                    <span>Open Form</span>
                    <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                    </svg>
                  </a>
                </div>
                <p className="text-[11px] text-muted-foreground">
                  Complete online registration with applicant details, guardian information, and document uploads.
                </p>
                <div className="flex items-center gap-2 pt-1">
                  <input
                    type="text"
                    readOnly
                    value={`${window.location.origin}/admissions/apply`}
                    className="w-full text-xs font-mono bg-muted/50 text-muted-foreground px-2.5 py-1.5 rounded-lg border border-border select-all"
                  />
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard.writeText(`${window.location.origin}/admissions/apply`)
                      setCopiedAppUrl(true)
                      setTimeout(() => setCopiedAppUrl(false), 2000)
                    }}
                    className="shrink-0 px-3 py-1.5 bg-primary/10 hover:bg-primary/15 text-primary text-xs font-semibold rounded-lg transition cursor-pointer"
                  >
                    {copiedAppUrl ? 'Copied!' : 'Copy Link'}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Metric Cards Grid */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-background p-5 rounded-xl border border-border shadow-xs">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                Total Enquiries
              </div>
              <div className="text-2xl font-bold text-foreground mt-2">
                {dashboardData?.total_enquiries || 0}
              </div>
              <Link to="/admissions/enquiries" className="text-xs text-primary hover:underline mt-2 inline-block">
                View Enquiry Log →
              </Link>
            </div>

            <div className="bg-background p-5 rounded-xl border border-border shadow-xs">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                Total Applications
              </div>
              <div className="text-2xl font-bold text-foreground mt-2">
                {dashboardData?.total_applications || 0}
              </div>
              <Link to="/admissions/applications" className="text-xs text-primary hover:underline mt-2 inline-block">
                View All Applications →
              </Link>
            </div>

            <div className="bg-background p-5 rounded-xl border border-border shadow-xs">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                Confirmed Admissions
              </div>
              <div className="text-2xl font-bold text-primary mt-2">
                {dashboardData?.status_counts?.admitted || 0}
              </div>
              <div className="text-xs text-muted-foreground mt-1">
                Conversion Rate: <strong>{dashboardData?.conversion_rate || 0}%</strong>
              </div>
            </div>

            <div className="bg-background p-5 rounded-xl border border-border shadow-xs">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                Pending Actions
              </div>
              <div className="text-2xl font-bold text-amber-600 mt-2">
                {(dashboardData?.status_counts?.submitted || 0) + (dashboardData?.status_counts?.under_review || 0)}
              </div>
              <div className="text-xs text-muted-foreground mt-1">
                Docs Pending Verification: <strong>{dashboardData?.pending_documents_count || 0}</strong>
              </div>
            </div>
          </div>

          {/* Admission Lifecycle Funnel Card */}
          <div className="bg-background rounded-xl border border-border p-5 shadow-xs space-y-4">
            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
              Admission Pipeline Funnel
            </h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3 text-center">
              <div className="bg-muted/50 p-3 rounded-lg border border-border">
                <span className="text-[11px] text-muted-foreground block">Drafts</span>
                <span className="text-lg font-bold text-foreground">{dashboardData?.status_counts?.draft || 0}</span>
              </div>
              <div className="bg-primary/10/50 p-3 rounded-lg border border-primary/30">
                <span className="text-[11px] text-primary font-medium block">Submitted</span>
                <span className="text-lg font-bold text-primary">{dashboardData?.status_counts?.submitted || 0}</span>
              </div>
              <div className="bg-amber-50/50 p-3 rounded-lg border border-amber-100">
                <span className="text-[11px] text-amber-700 font-medium block">Under Review</span>
                <span className="text-lg font-bold text-amber-900">{dashboardData?.status_counts?.under_review || 0}</span>
              </div>
              <div className="bg-blue-50/50 p-3 rounded-lg border border-blue-100">
                <span className="text-[11px] text-blue-700 font-medium block">Verified</span>
                <span className="text-lg font-bold text-blue-900">{dashboardData?.status_counts?.verified || 0}</span>
              </div>
              <div className="bg-purple-50/50 p-3 rounded-lg border border-purple-100">
                <span className="text-[11px] text-purple-700 font-medium block">Accepted</span>
                <span className="text-lg font-bold text-purple-900">{dashboardData?.status_counts?.accepted || 0}</span>
              </div>
              <div className="bg-yellow-50/50 p-3 rounded-lg border border-yellow-100">
                <span className="text-[11px] text-yellow-800 font-medium block">Waitlisted</span>
                <span className="text-lg font-bold text-yellow-900">{dashboardData?.status_counts?.waitlisted || 0}</span>
              </div>
              <div className="bg-primary/10 p-3 rounded-lg border border-primary/30">
                <span className="text-[11px] text-primary font-bold block">Admitted</span>
                <span className="text-lg font-bold text-emerald-900">{dashboardData?.status_counts?.admitted || 0}</span>
              </div>
              <div className="bg-rose-50/50 p-3 rounded-lg border border-rose-100">
                <span className="text-[11px] text-rose-700 font-medium block">Rejected</span>
                <span className="text-lg font-bold text-rose-900">{dashboardData?.status_counts?.rejected || 0}</span>
              </div>
            </div>
          </div>

          {/* Class Intake Capacity Overview */}
          <div className="bg-background rounded-xl border border-border overflow-hidden shadow-xs">
            <div className="p-4 border-b border-border flex items-center justify-between">
              <div>
                <h3 className="font-bold text-foreground text-sm">Class Intake Capacity & Availability</h3>
                <p className="text-xs text-muted-foreground">Monitor sanctioned seats vs confirmed enrolments per grade.</p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setCapacityForm({
                    academic_year: selectedYear,
                    class_grade: classGrades[0]?.id || '',
                    max_capacity: 40,
                  })
                  setIsCapacityModalOpen(true)
                }}
                className="px-3 py-1.5 text-xs font-semibold bg-background border border-border text-foreground rounded-lg hover:bg-muted/50 shadow-2xs cursor-pointer"
              >
                Configure Capacity
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-foreground">
                <thead className="bg-muted/50 text-xs font-semibold uppercase tracking-wider text-muted-foreground border-b border-border">
                  <tr>
                    <th className="py-3 px-4">Class Grade</th>
                    <th className="py-3 px-4">Sanctioned Capacity</th>
                    <th className="py-3 px-4">Current Enrolments</th>
                    <th className="py-3 px-4">Seats Available</th>
                    <th className="py-3 px-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 text-xs">
                  {capacities.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-6 text-center text-muted-foreground">
                        No specific capacities configured. Default capacity of 40 applies.
                      </td>
                    </tr>
                  ) : (
                    capacities.map((cap) => (
                      <tr key={cap.id} className="hover:bg-muted/50">
                        <td className="py-3 px-4 font-semibold text-foreground">{cap.class_grade_name}</td>
                        <td className="py-3 px-4 font-mono font-medium">{cap.max_capacity}</td>
                        <td className="py-3 px-4 font-mono font-medium">{cap.current_enrolments}</td>
                        <td className="py-3 px-4 font-mono font-bold text-primary">{cap.available_seats}</td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {cap.is_full ? (
                            <span className="px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-semibold text-[11px]">
                              Full / Overridden
                            </span>
                          ) : (
                            <span className="px-2 py-0.5 rounded bg-primary/10 text-primary border border-primary/30 font-semibold text-[11px]">
                              Intake Open
                            </span>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {/* Capacity Modal */}
      <Modal isOpen={isCapacityModalOpen} onClose={() => setIsCapacityModalOpen(false)} title="Configure Class Intake Capacity" maxWidth="max-w-md">
        <form onSubmit={handleSaveCapacity} className="space-y-4 text-xs">
          <div>
            <label className="block font-semibold text-foreground mb-1">Academic Year</label>
            <AppSelect
              value={capacityForm.academic_year}
              onChange={(e) => setCapacityForm((prev) => ({ ...prev, academic_year: e.target.value }))}
              className="w-full px-3 py-1.5 border rounded-lg"
            >
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>{y.name}</option>
              ))}
            </AppSelect>
          </div>
          <div>
            <label className="block font-semibold text-foreground mb-1">Class Grade *</label>
            <AppSelect
              required
              value={capacityForm.class_grade}
              onChange={(e) => setCapacityForm((prev) => ({ ...prev, class_grade: e.target.value }))}
              className="w-full px-3 py-1.5 border rounded-lg"
            >
              <option value="">Select Grade</option>
              {classGrades.map((g) => (
                <option key={g.id} value={g.id}>{g.name}</option>
              ))}
            </AppSelect>
          </div>
          <div>
            <label className="block font-semibold text-foreground mb-1">Sanctioned Intake Capacity *</label>
            <input
              type="number"
              min="1"
              required
              value={capacityForm.max_capacity}
              onChange={(e) => setCapacityForm((prev) => ({ ...prev, max_capacity: e.target.value }))}
              className="w-full px-3 py-1.5 border rounded-lg"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setIsCapacityModalOpen(false)} className="px-3 py-1.5 border rounded-lg">
              Cancel
            </button>
            <button type="submit" disabled={savingCapacity} className="px-3.5 py-1.5 bg-primary text-white rounded-lg font-semibold">
              {savingCapacity ? 'Saving...' : 'Save Capacity'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Enquiry Modal */}
      <EnquiryModal
        isOpen={isEnquiryModalOpen}
        onClose={() => setIsEnquiryModalOpen(false)}
        academicYears={academicYears}
        classGrades={classGrades}
        onSaved={() => setSelectedYear(selectedYear)}
      />

      {/* Application Form Modal */}
      <ApplicationFormModal
        isOpen={isAppModalOpen}
        onClose={() => setIsAppModalOpen(false)}
        academicYears={academicYears}
        classGrades={classGrades}
        onSaved={() => setSelectedYear(selectedYear)}
      />
    </div>
  )
}

export default AdmissionDashboardPage
