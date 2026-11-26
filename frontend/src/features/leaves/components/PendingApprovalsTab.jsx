import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'

export default function PendingApprovalsTab({
  applications = [],
  isLoading = false,
  onViewApplication = () => {},
  onOpenApprovalModal = () => {},
  onOpenCancellationModal = () => {},
}) {
  const pendingApps = applications.filter(
    (app) => app.status === 'PENDING' || app.status === 'CANCEL_REQUESTED'
  )

  return (
    <div className="space-y-4">
      <div className="bg-background p-4 rounded-xl border border-border shadow-xs flex items-center justify-between">
        <div>
          <h3 className="text-base font-semibold text-foreground">Pending Actions</h3>
          <p className="text-xs text-muted-foreground">
            Staff leave requests and cancellations awaiting School Administrator decision.
          </p>
        </div>
        <div className="text-xs text-muted-foreground">
          Total Awaiting Review: <strong className="text-primary">{pendingApps.length}</strong>
        </div>
      </div>

      <div className="bg-background rounded-xl border border-border shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-16 text-center text-muted-foreground">
            <div className="inline-block animate-spin h-6 w-6 border-2 border-primary border-t-transparent rounded-full mb-2"></div>
            <p className="text-sm">Loading pending applications...</p>
          </div>
        ) : pendingApps.length === 0 ? (
          <div className="py-16 text-center text-muted-foreground space-y-2">
            <svg className="w-12 h-12 mx-auto text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p className="text-base font-medium text-foreground">All caught up!</p>
            <p className="text-xs text-muted-foreground">There are no pending leave applications or cancellation requests.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider border-b border-border">
                <tr>
                  <th className="p-4">Staff Member</th>
                  <th className="p-4">Leave Type</th>
                  <th className="p-4">Dates</th>
                  <th className="p-4 text-center">Days</th>
                  <th className="p-4">Reason / Notes</th>
                  <th className="p-4 text-center">Action Required</th>
                  <th className="p-4 text-right">Decide</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {pendingApps.map((app) => (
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
                      {app.has_document && (
                        <span className="text-[10px] text-primary font-medium flex items-center gap-1 mt-0.5">
                          <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
                          </svg>
                          Document Attached
                        </span>
                      )}
                    </td>

                    <td className="p-4 text-center">
                      <Badge variant="warning">
                        {app.status === 'CANCEL_REQUESTED' ? 'Cancellation Req' : 'Pending Approval'}
                      </Badge>
                    </td>

                    <td className="p-4 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-2">
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => onViewApplication(app)}
                          className="text-xs"
                        >
                          Details
                        </Button>

                        {app.status === 'PENDING' ? (
                          <Button
                            variant="primary"
                            size="sm"
                            onClick={() => onOpenApprovalModal(app)}
                            className="text-xs"
                          >
                            Approve
                          </Button>
                        ) : (
                          <Button
                            variant="primary"
                            size="sm"
                            onClick={() => onOpenCancellationModal(app, true)}
                            className="text-xs bg-amber-600 hover:bg-amber-700 text-white"
                          >
                            Decide Cancel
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

