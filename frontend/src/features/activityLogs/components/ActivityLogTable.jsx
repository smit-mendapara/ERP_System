import React from 'react'
import Badge from '@/components/ui/AppBadge'

function getActionBadgeVariant(action) {
  switch (action) {
    case 'CREATE':
    case 'APPROVE':
      return 'success'
    case 'UPDATE':
    case 'ASSIGN':
      return 'primary'
    case 'DELETE':
    case 'REJECT':
      return 'danger'
    case 'LOGIN_FAILED':
    case 'CANCEL':
      return 'warning'
    case 'EXPORT':
    case 'VIEW':
    case 'LOGIN':
    case 'LOGOUT':
    case 'BULK_ACTION':
    default:
      return 'default'
  }
}

export function ActivityLogTable({
  logs = [],
  loading = false,
  totalCount = 0,
  currentPage = 1,
  pageSize = 25,
  onPageChange,
  onSelectLog,
}) {
  const formatTimestamp = (ts) => {
    if (!ts) return '-'
    const d = new Date(ts)
    return d.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  const totalPages = Math.ceil(totalCount / pageSize) || 1
  const startItem = totalCount === 0 ? 0 : (currentPage - 1) * pageSize + 1
  const endItem = Math.min(currentPage * pageSize, totalCount)

  if (loading) {
    return (
      <div className="bg-background rounded-xl border border-border overflow-hidden p-8">
        <div className="flex flex-col items-center justify-center space-y-3">
          <div className="w-8 h-8 border-3 border-primary border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm text-muted-foreground">Loading audit trail records...</p>
        </div>
      </div>
    )
  }

  if (logs.length === 0) {
    return (
      <div className="bg-background rounded-xl border border-border overflow-hidden p-12 text-center">
        <div className="mx-auto w-12 h-12 rounded-full bg-muted flex items-center justify-center text-muted-foreground mb-4">
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        </div>
        <h3 className="text-base font-semibold text-foreground mb-1">No Activity Logs Found</h3>
        <p className="text-sm text-muted-foreground max-w-sm mx-auto">
          No audit records match the current filters or search query. Try broadening your criteria or clearing filters.
        </p>
      </div>
    )
  }

  return (
    <div className="bg-background rounded-xl border border-border overflow-hidden shadow-xs">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm text-foreground">
          <thead className="bg-muted/50 text-xs font-semibold uppercase tracking-wider text-muted-foreground border-b border-border">
            <tr>
              <th className="py-3 px-4">Timestamp</th>
              <th className="py-3 px-4">Actor</th>
              <th className="py-3 px-4">Action</th>
              <th className="py-3 px-4">Module</th>
              <th className="py-3 px-4">Affected Entity</th>
              <th className="py-3 px-4">Description</th>
              <th className="py-3 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {logs.map((log) => (
              <tr key={log.id} className="hover:bg-muted/50 transition">
                {/* Timestamp */}
                <td className="py-3 px-4 whitespace-nowrap text-xs text-muted-foreground font-mono">
                  {formatTimestamp(log.timestamp || log.created_at)}
                </td>

                {/* Actor */}
                <td className="py-3 px-4 whitespace-nowrap">
                  <div className="flex items-center gap-2">
                    <div className="w-6 h-6 rounded-full bg-muted text-foreground flex items-center justify-center font-bold text-xs uppercase flex-shrink-0">
                      {log.actor_name ? log.actor_name.charAt(0) : 'S'}
                    </div>
                    <div className="text-xs">
                      <span className="font-medium text-foreground block truncate max-w-[140px]" title={log.actor_name || 'System'}>
                        {log.actor_name || 'System'}
                      </span>
                      {log.actor_username && (
                        <span className="text-muted-foreground block text-[11px]">@{log.actor_username}</span>
                      )}
                    </div>
                  </div>
                </td>

                {/* Action Badge */}
                <td className="py-3 px-4 whitespace-nowrap">
                  <Badge variant={getActionBadgeVariant(log.action)}>
                    {log.action_display || log.action}
                  </Badge>
                </td>

                {/* Module */}
                <td className="py-3 px-4 whitespace-nowrap">
                  <span className="text-xs font-medium px-2 py-0.5 rounded-md bg-muted text-foreground border border-border">
                    {log.module_display || log.module}
                  </span>
                </td>

                {/* Affected Entity */}
                <td className="py-3 px-4 text-xs">
                  <div className="max-w-[160px] truncate">
                    <span className="font-medium text-foreground">{log.entity_type || '—'}</span>
                    {log.entity_display && (
                      <span className="text-muted-foreground block truncate text-[11px]" title={log.entity_display}>
                        {log.entity_display}
                      </span>
                    )}
                  </div>
                </td>

                {/* Description */}
                <td className="py-3 px-4 text-xs text-muted-foreground">
                  <p className="line-clamp-2 max-w-md" title={log.description}>
                    {log.description}
                  </p>
                </td>

                {/* Actions */}
                <td className="py-3 px-4 text-right whitespace-nowrap">
                  <button
                    type="button"
                    onClick={() => onSelectLog(log)}
                    className="inline-flex items-center px-2.5 py-1 text-xs font-medium text-primary bg-primary/10 hover:bg-primary/15 rounded-md border border-primary/30 transition cursor-pointer"
                  >
                    Details
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination Controls */}
      <div className="bg-muted/50 px-4 py-3 border-t border-border flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-muted-foreground">
        <div>
          Showing <span className="font-semibold text-foreground">{startItem}</span> to{' '}
          <span className="font-semibold text-foreground">{endItem}</span> of{' '}
          <span className="font-semibold text-foreground">{totalCount}</span> entries
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => onPageChange(currentPage - 1)}
            disabled={currentPage <= 1}
            className={`px-3 py-1.5 rounded-md border text-xs font-medium transition ${
              currentPage <= 1
                ? 'border-border bg-background text-muted-foreground cursor-not-allowed'
                : 'border-border bg-background text-foreground hover:bg-muted cursor-pointer shadow-2xs'
            }`}
          >
            Previous
          </button>

          <span className="px-2 text-muted-foreground">
            Page {currentPage} of {totalPages}
          </span>

          <button
            type="button"
            onClick={() => onPageChange(currentPage + 1)}
            disabled={currentPage >= totalPages}
            className={`px-3 py-1.5 rounded-md border text-xs font-medium transition ${
              currentPage >= totalPages
                ? 'border-border bg-background text-muted-foreground cursor-not-allowed'
                : 'border-border bg-background text-foreground hover:bg-muted cursor-pointer shadow-2xs'
            }`}
          >
            Next
          </button>
        </div>
      </div>
    </div>
  )
}

export default ActivityLogTable
