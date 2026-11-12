import { useState } from 'react'
import Modal from '../../../components/ui/Modal'
import Button from '../../../components/ui/Button'
import Badge from '../../../components/ui/Badge'

export default function StaffInvitationModal({
  isOpen,
  onClose,
  invitation,
  staffName,
  employeeId,
  onRegenerate
}) {
  const [copied, setCopied] = useState(false)
  const [regenerating, setRegenerating] = useState(false)

  if (!invitation) return null

  // Ensure full URL
  const linkPath = invitation.link?.startsWith('http')
    ? invitation.link
    : `${window.location.origin}${invitation.link || `/staff-invite/${invitation.token}`}`

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(linkPath)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      // Fallback
      setCopied(false)
    }
  }

  const handleRegenerateClick = async () => {
    if (!onRegenerate) return
    setRegenerating(true)
    try {
      await onRegenerate()
    } finally {
      setRegenerating(false)
    }
  }

  const getStatusBadge = (status) => {
    switch (status) {
      case 'ACCEPTED':
        return <Badge variant="success">Accepted</Badge>
      case 'PENDING':
        return <Badge variant="warning">Pending (24h validity)</Badge>
      case 'EXPIRED':
        return <Badge variant="danger">Expired</Badge>
      case 'REVOKED':
        return <Badge variant="neutral">Revoked</Badge>
      default:
        return <Badge variant="neutral">{status}</Badge>
    }
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Staff Login Invitation Link"
      size="md"
    >
      <div className="space-y-4">
        {staffName && (
          <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-500 uppercase font-semibold">Staff Member</p>
              <p className="text-sm font-medium text-slate-900">{staffName}</p>
            </div>
            {employeeId && (
              <span className="font-mono text-xs px-2 py-1 bg-white border border-slate-200 rounded text-slate-700">
                {employeeId}
              </span>
            )}
          </div>
        )}

        <div className="flex items-center justify-between">
          <span className="text-sm text-slate-600 font-medium">Status:</span>
          {getStatusBadge(invitation.status)}
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
            Single-Use Registration Link
          </label>
          <div className="flex items-center gap-2">
            <input
              type="text"
              readOnly
              value={linkPath}
              className="w-full text-xs font-mono bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-slate-800 select-all focus:outline-hidden"
              onClick={(e) => e.target.select()}
            />
            <Button
              type="button"
              variant={copied ? 'success' : 'primary'}
              size="sm"
              onClick={handleCopy}
              className="shrink-0"
            >
              {copied ? 'Copied!' : 'Copy Link'}
            </Button>
          </div>
        </div>

        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs text-amber-800 space-y-1">
          <p className="font-semibold flex items-center gap-1.5">
            <svg className="w-4 h-4 text-amber-600 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            Security & Expiry Notice
          </p>
          <p>
            This link is single-use and will expire in 24 hours. The staff member will be prompted to choose their own username and password. No privileged roles can be selected through this link.
          </p>
          {invitation.expires_at && (
            <p className="text-[11px] text-amber-700 mt-1">
              Expires at: {new Date(invitation.expires_at).toLocaleString()}
            </p>
          )}
        </div>

        <div className="flex items-center justify-between pt-2 border-t border-slate-100">
          {onRegenerate ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleRegenerateClick}
              disabled={regenerating}
            >
              {regenerating ? 'Regenerating...' : 'Regenerate Link'}
            </Button>
          ) : <div />}
          <Button type="button" variant="secondary" size="sm" onClick={onClose}>
            Done
          </Button>
        </div>
      </div>
    </Modal>
  )
}

