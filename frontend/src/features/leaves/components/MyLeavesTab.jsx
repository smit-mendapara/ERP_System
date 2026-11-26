import { useState } from 'react'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
export default function MyLeavesTab({
  balances = [],
  applications = [],
  isLoading = false,
  academicYears = [],
  selectedYearId = '',
  onSelectYear = () => {},
  onOpenApplyModal = () => {},
  onViewApplication = () => {},
  onOpenCancellation = () => {},
}) {
  const [statusFilter, setStatusFilter] = useState('')

  const filteredApps = applications.filter((app) => {
    if (statusFilter && app.status !== statusFilter) return false
    return true
  })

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

  return (
    <div className="space-y-6">
      {/* Balances Overview Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {balances.map((b) => (
          <div
            key={b.leave_type_id}
            className="bg-background p-3.5 rounded-xl border border-border shadow-xs flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[10px] uppercase font-bold tracking-wider text-muted-foreground truncate">
                  {b.leave_type_code}
                </span>
                <span
                  className={`text-[9px] px-1.5 py-0.5 rounded-full font-semibold ${
                    b.is_paid ? 'bg-primary/10 text-primary' : 'bg-muted text-muted-foreground'
                  }`}
                >
                  {b.is_paid ? 'Paid' : 'Unpaid'}
                </span>
              </div>
              <h4 className="font-bold text-foreground text-xs truncate" title={b.leave_type_name}>
                {b.leave_type_name}
              </h4>
            </div>

            <div className="pt-2 mt-2 border-t border-border">
              {b.is_paid ? (
                <>
                  <div className="text-xl font-bold text-foreground leading-none">
                    {b.remaining_balance}
                    <span className="text-[11px] font-normal text-muted-foreground ml-1">days left</span>
                  </div>
                  <div className="text-[10px] text-muted-foreground mt-1">
                    Used: {b.approved_days} | Alloc: {b.total_credited_days}
                  </div>
                </>
              ) : (
                <>
                  <div className="text-xl font-bold text-foreground leading-none">
                    {b.approved_days}
                    <span className="text-[11px] font-normal text-muted-foreground ml-1">taken</span>
                  </div>
                  <div className="text-[10px] text-muted-foreground mt-1">No quota limit</div>
                </>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Action Header & Filters */}
      <div className="bg-background p-4 rounded-xl border border-border shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          {/* Year selector */}
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Year:</span>
            <AppSelect
              value={selectedYearId}
              onChange={(e) => onSelectYear(e.target.value)}
              className="text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              {academicYears.map((y) => (
                <option key={y.id} value={y.id}>
                  {y.name} {y.is_active ? '(Active)' : ''}
                </option>
              ))}
            </AppSelect>
          </div>

          {/* Status filter */}
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Status:</span>
            <AppSelect
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="text-xs rounded-lg border border-border p-2 bg-background text-foreground focus:ring-2 focus:ring-ring"
            >
              <option value="">All Statuses</option>
              <option value="PENDING">Pending</option>
              <option value="APPROVED">Approved</option>
              <option value="REJECTED">Rejected</option>
              <option value="CANCEL_REQUESTED">Cancellation Requested</option>
              <option value="CANCELLED">Cancelled</option>
            </AppSelect>
          </div>
        </div>

        <Button variant="primary" onClick={onOpenApplyModal} className="shrink-0 text-xs sm:text-sm">
          <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          Apply for Leave
        </Button>
      </div>

      {/* Applications Table */}
      <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-16 text-center text-muted-foreground">
            <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2"></div>
            <p className="text-sm">Loading leave applications...</p>
          </div>
        ) : filteredApps.length === 0 ? (
          <div className="py-16 text-center text-muted-foreground space-y-3">
            <svg className="w-12 h-12 mx-auto text-muted-foreground/70" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <p className="text-base font-medium text-foreground">No leave applications found</p>
            <p className="text-xs text-muted-foreground max-w-sm mx-auto">
              You haven't submitted any leave requests for the selected filter period.
            </p>
            <Button variant="primary" size="sm" onClick={onOpenApplyModal}>
              Apply for Leave
            </Button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider border-b border-border">
                <tr>
                  <th className="p-4">Leave Type</th>
                  <th className="p-4">Dates</th>
                  <th className="p-4 text-center">Days</th>
                  <th className="p-4">Reason</th>
                  <th className="p-4 text-center">Status</th>
                  <th className="p-4">Submitted</th>
                  <th className="p-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredApps.map((app) => (
                  <tr key={app.id} className="hover:bg-muted/50 transition">
                    <td className="p-4 font-semibold text-foreground">
                      <div>{app.leave_type_name}</div>
                      <div className="text-[11px] text-muted-foreground font-normal">
                        {app.is_paid ? 'Paid' : 'Unpaid'}
                      </div>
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
                        <div className="text-[10px] text-primary font-normal">
                          {app.half_day_period === 'FIRST_HALF' ? 'Morning Half' : 'Afternoon Half'}
                        </div>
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
                      <div className="inline-flex items-center gap-1.5">
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => onViewApplication(app)}
                          className="text-xs"
                        >
                          View
                        </Button>
                        {app.status === 'PENDING' && (
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => onOpenCancellation(app, false)}
                            className="text-xs text-rose-600 hover:bg-rose-50"
                          >
                            Cancel
                          </Button>
                        )}
                        {app.status === 'APPROVED' && (
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => onOpenCancellation(app, false)}
                            className="text-xs text-amber-700 hover:bg-amber-50"
                          >
                            Req Cancel
                          </Button>
                        )}
                      </div>
                    </td>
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

