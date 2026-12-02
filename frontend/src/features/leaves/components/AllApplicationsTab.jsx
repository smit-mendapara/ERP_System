import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import AppPagination from '@/components/ui/AppPagination'
import leavesApi from '../api/leavesApi'

import AppSelect from '@/components/ui/AppSelect'
export default function AllApplicationsTab({
  applications = [],
  isLoading = false,
  academicYears = [],
  leaveTypes = [],
  filters,
  totalCount: totalCountProp,
  totalPages,
  onFilterChange,
  onViewApplication = () => {},
}) {
  const getStatusBadgeVariant = (status) => {
    switch (status) {
      case 'APPROVED':
        return 'success'
      case 'PENDING':
        return 'warning'
      case 'CANCEL_REQUESTED':
        return 'warning'
      case 'REJECTED':
      case 'CANCELLED':
        return 'danger'
      default:
        return 'default'
    }
  }

  const handleExportCsv = () => {
    const params = {}
    if (filters.academicYear) params.academic_year = filters.academicYear
    if (filters.leaveType) params.leave_type = filters.leaveType
    if (filters.status) params.status = filters.status
    if (filters.month) params.month = filters.month
    const url = leavesApi.getExportCsvUrl(params)
    window.open(url, '_blank')
  }

  const totalCount = totalCountProp ?? applications.length
  const pendingCount = applications.filter((a) => a.status === 'PENDING').length
  const approvedCount = applications.filter((a) => a.status === 'APPROVED').length
  const rejectedCount = applications.filter((a) => a.status === 'REJECTED').length

  return (
    <div className="space-y-4">
      {/* Filters and Search Bar */}
      <div className="bg-background p-5 rounded-xl border border-border shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-foreground">Leave Applications Directory</h3>
            <p className="text-xs text-muted-foreground">
              Audit, filter, and review historical and active staff leave records.
            </p>
          </div>

          <Button variant="secondary" onClick={handleExportCsv} className="text-xs shrink-0">
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Export to CSV
          </Button>
        </div>

        {/* Filters Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 pt-2 border-t border-border">
          {/* Search */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Search Staff / Reason
            </label>
            <input
              type="text"
              placeholder="Search..."
              value={filters.search}
              onChange={(e) => onFilterChange('search', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 focus:ring-2 focus:ring-ring"
            />
          </div>

          {/* Academic Year */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Academic Year
            </label>
            <AppSelect
              value={filters.academicYear}
              onChange={(e) => onFilterChange('academicYear', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Academic Years</option>
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Month */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Month
            </label>
            <AppSelect
              value={filters.month || ''}
              onChange={(e) => onFilterChange('month', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Months</option>
              <option value="1">January</option>
              <option value="2">February</option>
              <option value="3">March</option>
              <option value="4">April</option>
              <option value="5">May</option>
              <option value="6">June</option>
              <option value="7">July</option>
              <option value="8">August</option>
              <option value="9">September</option>
              <option value="10">October</option>
              <option value="11">November</option>
              <option value="12">December</option>
            </AppSelect>
          </div>

          {/* Leave Type */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Leave Classification
            </label>
            <AppSelect
              value={filters.leaveType}
              onChange={(e) => onFilterChange('leaveType', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Leave Types</option>
              {leaveTypes.map((lt) => (
                <option key={lt.id} value={lt.id}>
                  {lt.name}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Status */}
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Application Status
            </label>
            <AppSelect
              value={filters.status}
              onChange={(e) => onFilterChange('status', e.target.value)}
              className="w-full text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Statuses</option>
              <option value="PENDING">Pending</option>
              <option value="APPROVED">Approved</option>
              <option value="REJECTED">Rejected</option>
              <option value="CANCEL_REQUESTED">Cancellation Requested</option>
              <option value="CANCELLED">Cancelled</option>
            </AppSelect>
          </div>

          {/* Reset Filters */}
          <div className="flex items-end">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                onFilterChange('search', '')
                onFilterChange('leaveType', '')
                onFilterChange('status', '')
                onFilterChange('month', '')
              }}
              className="w-full text-xs py-2"
            >
              Clear Filters
            </Button>
          </div>
        </div>

        {/* Counters */}
        <div className="flex items-center gap-3 pt-2 text-xs text-muted-foreground">
          <span>
            Total: <strong className="text-foreground">{totalCount}</strong>
          </span>
          <span>•</span>
          <span>
            Pending: <strong className="text-amber-600">{pendingCount}</strong>
          </span>
          <span>•</span>
          <span>
            Approved: <strong className="text-primary">{approvedCount}</strong>
          </span>
          <span>•</span>
          <span>
            Rejected: <strong className="text-rose-600">{rejectedCount}</strong>
          </span>
        </div>
      </div>

      {/* Applications Directory Table */}
      <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-16 text-center text-muted-foreground">
            <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2"></div>
            <p className="text-sm">Loading applications directory...</p>
          </div>
        ) : applications.length === 0 ? (
          <div className="py-16 text-center text-muted-foreground space-y-2">
            <svg className="w-12 h-12 mx-auto text-muted-foreground/70" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <p className="text-base font-medium text-foreground">No applications found</p>
            <p className="text-xs text-muted-foreground">Try adjusting your filters or search terms.</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider border-b border-border">
                <tr>
                  <th className="p-4">Staff Member</th>
                  <th className="p-4">Classification</th>
                  <th className="p-4">Dates</th>
                  <th className="p-4 text-center">Days</th>
                  <th className="p-4">Reason</th>
                  <th className="p-4 text-center">Status</th>
                  <th className="p-4">Submitted</th>
                  <th className="p-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {applications.map((app) => (
                  <tr key={app.id} className="hover:bg-muted/50 transition">
                    <td className="p-4">
                      <div className="font-semibold text-foreground">{app.staff_name}</div>
                      <div className="text-xs text-muted-foreground">
                        {app.staff_employee_id} {app.department_name && `• ${app.department_name}`}
                      </div>
                    </td>

                    <td className="p-4">
                      <Badge variant={app.is_paid ? 'primary' : 'default'}>
                        {app.leave_type_name}
                      </Badge>
                    </td>

                    <td className="p-4 text-xs font-medium text-foreground whitespace-nowrap">
                      {app.start_date === app.end_date ? (
                        app.start_date
                      ) : (
                        <span>
                          {app.start_date} → {app.end_date}
                        </span>
                      )}
                      {app.is_half_day && (
                        <span className="text-[10px] text-primary block">
                          ({app.half_day_period === 'FIRST_HALF' ? 'Morning Half' : 'Afternoon Half'})
                        </span>
                      )}
                    </td>

                    <td className="p-4 text-center font-bold text-primary text-xs">
                      {app.applied_days}
                    </td>

                    <td className="p-4 text-xs text-muted-foreground max-w-xs">
                      <p className="truncate" title={app.reason}>
                        {app.reason}
                      </p>
                    </td>

                    <td className="p-4 text-center">
                      <Badge variant={getStatusBadgeVariant(app.status)}>
                        {app.status_display}
                      </Badge>
                    </td>

                    <td className="p-4 text-xs text-muted-foreground whitespace-nowrap">
                      {new Date(app.submitted_at).toLocaleDateString()}
                    </td>

                    <td className="p-4 text-right whitespace-nowrap">
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => onViewApplication(app)}
                        className="text-xs"
                      >
                        View
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <AppPagination
            page={filters.page || 1}
            totalPages={totalPages || 1}
            totalCount={totalCount ?? applications.length}
            onPageChange={(p) => onFilterChange('page', p)}
          />
        </>
      )}
      </div>
    </div>
  )
}

