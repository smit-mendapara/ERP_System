import React from 'react'
import Modal from '@/components/ui/AppModal'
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

export function ActivityLogDetailModal({ log, isOpen, onClose }) {
  if (!log) return null

  const formatTimestamp = (ts) => {
    if (!ts) return '-'
    const d = new Date(ts)
    return d.toLocaleString('en-US', {
      dateStyle: 'medium',
      timeStyle: 'medium',
    })
  }

  const renderValue = (val) => {
    if (val === null || val === undefined) {
      return <span className="text-muted-foreground italic">null</span>
    }
    if (typeof val === 'boolean') {
      return (
        <span className={val ? 'text-primary font-semibold' : 'text-rose-700 font-semibold'}>
          {val ? 'true' : 'false'}
        </span>
      )
    }
    if (typeof val === 'object') {
      return <pre className="text-xs font-mono bg-muted/50 p-1.5 rounded">{JSON.stringify(val, null, 2)}</pre>
    }
    return <span>{String(val)}</span>
  }

  const hasChanges = log.changes && Object.keys(log.changes).length > 0
  const hasMetadata = log.metadata && Object.keys(log.metadata).length > 0

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Activity Log Details" maxWidth="max-w-2xl">
      <div className="space-y-6">
        {/* Basic Information Grid */}
        <div className="bg-muted/50 rounded-xl p-4 border border-border grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <div>
            <div className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1">
              Timestamp
            </div>
            <div className="font-semibold text-foreground">{formatTimestamp(log.timestamp || log.created_at)}</div>
          </div>

          <div>
            <div className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1">
              Action & Module
            </div>
            <div className="flex items-center gap-2">
              <Badge variant={getActionBadgeVariant(log.action)}>
                {log.action_display || log.action}
              </Badge>
              <span className="text-xs font-medium px-2 py-0.5 rounded-md bg-muted text-foreground">
                {log.module_display || log.module}
              </span>
            </div>
          </div>

          <div>
            <div className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1">
              Actor
            </div>
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-full bg-primary/15 text-primary flex items-center justify-center font-bold text-xs uppercase">
                {log.actor_name ? log.actor_name.charAt(0) : 'S'}
              </div>
              <div>
                <span className="font-medium text-foreground block leading-tight">
                  {log.actor_name || 'System / Automated'}
                </span>
                {log.actor_username && (
                  <span className="text-xs text-muted-foreground">@{log.actor_username}</span>
                )}
              </div>
            </div>
          </div>

          <div>
            <div className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1">
              Affected Entity
            </div>
            <div className="text-foreground">
              <span className="font-medium">{log.entity_type || 'N/A'}</span>
              {log.entity_display && (
                <span className="text-muted-foreground block text-xs truncate" title={log.entity_display}>
                  {log.entity_display}
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Description */}
        <div>
          <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-1.5">
            Event Description
          </h4>
          <div className="p-3 bg-background rounded-lg border border-border text-sm text-foreground leading-relaxed">
            {log.description}
          </div>
        </div>

        {/* Changes Diff Table (if applicable) */}
        {hasChanges && (
          <div>
            <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">
              Field-Level Changes
            </h4>
            <div className="overflow-x-auto rounded-lg border border-border">
              <table className="w-full text-xs text-left">
                <thead className="bg-muted text-foreground font-semibold border-b border-border">
                  <tr>
                    <th className="py-2.5 px-3">Field</th>
                    <th className="py-2.5 px-3">Previous Value</th>
                    <th className="py-2.5 px-3">New Value</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {Object.entries(log.changes).map(([field, delta]) => (
                    <tr key={field} className="hover:bg-muted/50">
                      <td className="py-2.5 px-3 font-mono font-medium text-foreground bg-muted/50 whitespace-nowrap">
                        {field}
                      </td>
                      <td className="py-2.5 px-3 bg-rose-50/40 text-rose-800 break-all">
                        {renderValue(delta?.old)}
                      </td>
                      <td className="py-2.5 px-3 bg-primary/10/40 text-primary break-all font-medium">
                        {renderValue(delta?.new)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Metadata Details (if applicable) */}
        {hasMetadata && (
          <div>
            <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">
              Operation Metadata
            </h4>
            <div className="bg-muted/50 rounded-lg border border-border p-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                {Object.entries(log.metadata).map(([key, val]) => (
                  <div key={key} className="flex flex-col">
                    <span className="font-mono text-muted-foreground font-semibold">{key}:</span>
                    <span className="text-foreground font-medium break-all">
                      {typeof val === 'object' ? JSON.stringify(val) : String(val)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Technical Audit Context (IP, User Agent, UUID) */}
        <div className="border-t border-border pt-4 text-xs text-muted-foreground space-y-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span>
              <strong className="text-foreground">Record ID:</strong>{' '}
              <span className="font-mono text-muted-foreground">{log.id}</span>
            </span>
            {log.ip_address && (
              <span>
                <strong className="text-foreground">Client IP:</strong>{' '}
                <span className="font-mono">{log.ip_address}</span>
              </span>
            )}
          </div>
          {log.user_agent && (
            <div className="truncate text-[11px] text-muted-foreground" title={log.user_agent}>
              <strong>User Agent:</strong> {log.user_agent}
            </div>
          )}
        </div>

        {/* Modal Action Buttons */}
        <div className="flex justify-end pt-2 border-t border-border">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium rounded-lg border border-border bg-background text-foreground hover:bg-muted/50 transition cursor-pointer"
          >
            Close
          </button>
        </div>
      </div>
    </Modal>
  )
}

export default ActivityLogDetailModal
