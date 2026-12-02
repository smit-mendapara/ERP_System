import { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import leavesApi from '../api/leavesApi'
import { academicsApi } from '../../academics/api/academicsApi'

import MyLeavesTab from '../components/MyLeavesTab'
import PendingApprovalsTab from '../components/PendingApprovalsTab'
import AllApplicationsTab from '../components/AllApplicationsTab'
import LeaveTypesAndAllocationsTab from '../components/LeaveTypesAndAllocationsTab'

import ApplyLeaveModal from '../components/ApplyLeaveModal'
import LeaveApplicationDetailModal from '../components/LeaveApplicationDetailModal'
import LeaveApprovalModal from '../components/LeaveApprovalModal'
import LeaveCancellationModal from '../components/LeaveCancellationModal'

export default function LeavesPage() {
  const { isSchoolAdmin, user, roles, logout } = useAuth()
  const isParent = Boolean(user?.is_guardian) || roles?.some((r) => ['Guardian', 'Parent'].includes(r))

  // Tab state
  const [activeTab, setActiveTab] = useState(isSchoolAdmin ? 'pending' : 'myleaves')

  if (isParent) {
    return (
      <div className="max-w-xl mx-auto mt-12 p-8 bg-background border border-border rounded-2xl shadow-sm text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-amber-500/10 text-amber-600 flex items-center justify-center mx-auto text-xl font-bold">
          ⚠️
        </div>
        <h2 className="text-lg font-bold text-foreground">Access Restricted</h2>
        <p className="text-xs text-muted-foreground leading-relaxed">
          Staff Leaves management is restricted to school staff and administrative accounts. Parent accounts cannot access staff leave applications.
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

  // Modals state
  const [applyModalOpen, setApplyModalOpen] = useState(false)
  const [detailModalOpen, setDetailModalOpen] = useState(false)
  const [selectedApplication, setSelectedApplication] = useState(null)
  const [approvalModalOpen, setApprovalModalOpen] = useState(false)
  const [cancellationModalOpen, setCancellationModalOpen] = useState(false)
  const [isDecidingCancellation, setIsDecidingCancellation] = useState(false)

  // Filters state
  const [filters, setFilters] = useState({
    academicYear: '',
    leaveType: '',
    status: '',
    month: '',
    search: '',
    page: 1,
  })

  // 1. Fetch Academic Years
  const { data: academicYears = [] } = useQuery({
    queryKey: ['academic-years'],
    queryFn: () => academicsApi.getAcademicYears(),
  })

  // Default active academic year
  const activeYearId = useMemo(() => {
    if (filters.academicYear) return filters.academicYear
    const active = academicYears.find((y) => y.is_active) || academicYears[0]
    return active?.id || ''
  }, [academicYears, filters.academicYear])

  // 2. Fetch Leave Types
  const { data: leaveTypes = [] } = useQuery({
    queryKey: ['leave-types'],
    queryFn: () => leavesApi.getLeaveTypes(),
  })

  // 3. Fetch Balances (for current user / staff)
  const { data: balances = [] } = useQuery({
    queryKey: ['leave-balances', activeYearId],
    queryFn: () => leavesApi.getBalances({ academic_year: activeYearId }),
    enabled: Boolean(activeYearId),
  })

  // 4. Fetch Applications with filters
  const queryParams = useMemo(() => {
    const params = {}
    if (filters.academicYear || activeYearId) {
      params.academic_year = filters.academicYear || activeYearId
    }
    if (filters.leaveType) params.leave_type = filters.leaveType
    if (filters.status) params.status = filters.status
    if (filters.month) params.month = filters.month
    if (filters.search) params.search = filters.search
    if (filters.page) params.page = filters.page
    return params
  }, [filters, activeYearId])

  const { data: applicationsData, isLoading: isAppsLoading } = useQuery({
    queryKey: ['leave-applications', queryParams],
    queryFn: () => leavesApi.getApplications(queryParams),
  })

  const applications = applicationsData?.results || (Array.isArray(applicationsData) ? applicationsData : [])
  const totalCount = applicationsData?.count ?? applications.length
  const totalPages = Math.ceil(totalCount / 20) || 1

  // 5. Fetch Dashboard Metrics (Admin only)
  const { data: metrics = {} } = useQuery({
    queryKey: ['leave-dashboard-metrics', activeYearId],
    queryFn: () => leavesApi.getDashboardMetrics({ academic_year: activeYearId }),
    enabled: Boolean(isSchoolAdmin && activeYearId),
  })

  const handleFilterChange = (key, value) => {
    setFilters((prev) => ({
      ...prev,
      [key]: value,
      page: key === 'page' ? value : 1,
    }))
  }

  const handleViewApplication = (app) => {
    setSelectedApplication(app)
    setDetailModalOpen(true)
  }

  const handleOpenApprovalModal = (app) => {
    setSelectedApplication(app)
    setDetailModalOpen(false)
    setApprovalModalOpen(true)
  }

  const handleOpenCancellationModal = (app, isDeciding = false) => {
    setSelectedApplication(app)
    setIsDecidingCancellation(isDeciding)
    setDetailModalOpen(false)
    setCancellationModalOpen(true)
  }

  const pendingApprovalsCount =
    (metrics.pending_applications || 0) + (metrics.cancel_requested_applications || 0)

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Staff Leave Management</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Manage leave applications, quota allocations, working day calculations, and attendance integration.
          </p>
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center rounded-xl bg-muted p-1 border border-border">
          {isSchoolAdmin && (
            <>
              <button
                onClick={() => setActiveTab('pending')}
                className={`flex items-center gap-1.5 px-3 py-2 text-xs font-semibold rounded-lg transition ${activeTab === 'pending'
                  ? 'bg-background text-primary shadow-xs'
                  : 'text-muted-foreground hover:text-foreground'
                  }`}
              >
                <span>Pending Approvals</span>
                {pendingApprovalsCount > 0 && (
                  <span className="w-5 h-5 rounded-full bg-amber-500 text-white text-[10px] flex items-center justify-center font-bold">
                    {pendingApprovalsCount}
                  </span>
                )}
              </button>

              <button
                onClick={() => setActiveTab('all')}
                className={`px-3 py-2 text-xs font-semibold rounded-lg transition ${activeTab === 'all'
                  ? 'bg-background text-primary shadow-xs'
                  : 'text-muted-foreground hover:text-foreground'
                  }`}
              >
                All Applications
              </button>
            </>
          )}

          <button
            onClick={() => setActiveTab('myleaves')}
            className={`px-3 py-2 text-xs font-semibold rounded-lg transition ${activeTab === 'myleaves'
              ? 'bg-background text-primary shadow-xs'
              : 'text-muted-foreground hover:text-foreground'
              }`}
          >
            My Leaves & Balances
          </button>

          {isSchoolAdmin && (
            <button
              onClick={() => setActiveTab('types')}
              className={`px-3 py-2 text-xs font-semibold rounded-lg transition ${activeTab === 'types'
                ? 'bg-background text-primary shadow-xs'
                : 'text-muted-foreground hover:text-foreground'
                }`}
            >
              Classifications & Quotas
            </button>
          )}
        </div>
      </div>

      {/* Admin KPI Metrics Bar */}
      {isSchoolAdmin && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="bg-background p-4 rounded-xl border border-border shadow-xs">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider block">
              Pending Review
            </span>
            <div className="text-2xl font-bold text-amber-600 mt-1">
              {metrics.pending_applications || 0}
            </div>
            <span className="text-[11px] text-muted-foreground">Applications awaiting decision</span>
          </div>

          <div className="bg-background p-4 rounded-xl border border-border shadow-xs">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider block">
              Cancellation Requests
            </span>
            <div className="text-2xl font-bold text-rose-600 mt-1">
              {metrics.cancel_requested_applications || 0}
            </div>
            <span className="text-[11px] text-muted-foreground">Staff cancellation reviews</span>
          </div>

          <div className="bg-background p-4 rounded-xl border border-border shadow-xs">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider block">
              On Leave Today
            </span>
            <div className="text-2xl font-bold text-primary mt-1">
              {metrics.on_leave_today || 0}
            </div>
            <span className="text-[11px] text-muted-foreground">Active approved leave today</span>
          </div>

          <div className="bg-background p-4 rounded-xl border border-border shadow-xs">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider block">
              Approved This Month
            </span>
            <div className="text-2xl font-bold text-primary mt-1">
              {metrics.approved_this_month || 0}
            </div>
            <span className="text-[11px] text-muted-foreground">Decided within calendar month</span>
          </div>
        </div>
      )}

      {/* Tab Panels */}
      {activeTab === 'pending' && isSchoolAdmin && (
        <PendingApprovalsTab
          applications={applications}
          isLoading={isAppsLoading}
          onViewApplication={handleViewApplication}
          onOpenApprovalModal={handleOpenApprovalModal}
          onOpenCancellationModal={handleOpenCancellationModal}
        />
      )}

      {activeTab === 'all' && isSchoolAdmin && (
        <AllApplicationsTab
          applications={applications}
          isLoading={isAppsLoading}
          academicYears={academicYears}
          leaveTypes={leaveTypes}
          filters={filters}
          totalCount={totalCount}
          totalPages={totalPages}
          onFilterChange={handleFilterChange}
          onViewApplication={handleViewApplication}
        />
      )}

      {activeTab === 'myleaves' && (
        <MyLeavesTab
          balances={balances}
          applications={applications}
          isLoading={isAppsLoading}
          academicYears={academicYears}
          selectedYearId={filters.academicYear || activeYearId}
          onSelectYear={(yearId) => handleFilterChange('academicYear', yearId)}
          onOpenApplyModal={() => setApplyModalOpen(true)}
          onViewApplication={handleViewApplication}
          onOpenCancellation={handleOpenCancellationModal}
        />
      )}

      {activeTab === 'types' && isSchoolAdmin && (
        <LeaveTypesAndAllocationsTab
          leaveTypes={leaveTypes}
          academicYears={academicYears}
          selectedYearId={filters.academicYear || activeYearId}
          onSelectYear={(yearId) => handleFilterChange('academicYear', yearId)}
        />
      )}

      {/* Modals */}
      {applyModalOpen && (
        <ApplyLeaveModal
          isOpen={applyModalOpen}
          onClose={() => setApplyModalOpen(false)}
          academicYears={academicYears}
          leaveTypes={leaveTypes.filter((lt) => lt.is_active)}
          balances={balances}
          defaultAcademicYearId={filters.academicYear || activeYearId}
        />
      )}

      {detailModalOpen && (
        <LeaveApplicationDetailModal
          isOpen={detailModalOpen}
          onClose={() => {
            setDetailModalOpen(false)
            setSelectedApplication(null)
          }}
          application={selectedApplication}
          isSchoolAdmin={isSchoolAdmin}
          onOpenApprovalModal={handleOpenApprovalModal}
          onOpenCancellationModal={handleOpenCancellationModal}
        />
      )}

      {approvalModalOpen && (
        <LeaveApprovalModal
          isOpen={approvalModalOpen}
          onClose={() => {
            setApprovalModalOpen(false)
            setSelectedApplication(null)
          }}
          application={selectedApplication}
        />
      )}

      {cancellationModalOpen && (
        <LeaveCancellationModal
          isOpen={cancellationModalOpen}
          onClose={() => {
            setCancellationModalOpen(false)
            setSelectedApplication(null)
          }}
          application={selectedApplication}
          isDeciding={isDecidingCancellation}
        />
      )}
    </div>
  )
}

