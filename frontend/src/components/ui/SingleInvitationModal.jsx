import { useState } from 'react'
import Modal from './Modal'
import Button from './Button'
import Badge from './Badge'

export default function SingleInvitationModal({
  isOpen,
  onClose,
  title = 'Portal Login Invitation Link',
  personLabel = 'Account Holder',
  personName,
  identifier,
  invitation,
  invitePathPrefix,
  onRegenerate,
}) {
  const [copied, setCopied] = useState(false)
  const [regenerating, setRegenerating] = useState(false)

  if (!invitation) return null

  const rawToken = invitation.raw_token || invitation.token
  const linkPath = invitation.invite_link || invitation.link || `${invitePathPrefix}/${rawToken}`
  const fullUrl = linkPath?.startsWith('http')
    ? linkPath
    : `${window.location.origin}${linkPath}`

  const status = invitation.invitation?.effective_status || invitation.invitation?.status || invitation.status || 'PENDING'

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(fullUrl)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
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

  const getStatusBadge = (st) => {
    switch (st) {
      case 'ACCEPTED':
        return <Badge variant="success">Accepted</Badge>
      case 'PENDING':
        return <Badge variant="warning">Pending (24h validity)</Badge>
      case 'EXPIRED':
        return <Badge variant="danger">Expired</Badge>
      case 'REVOKED':
        return <Badge variant="neutral">Revoked</Badge>
      default:
        return <Badge variant="neutral">{st}</Badge>
    }
  }

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={title} size="md">
      <div className="space-y-4">
        {personName && (
          <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-500 uppercase font-semibold">{personLabel}</p>
              <p className="text-sm font-medium text-slate-900">{personName}</p>
            </div>
            {identifier && (
              <span className="font-mono text-xs px-2 py-1 bg-white border border-slate-200 rounded text-slate-700">
                {identifier}
              </span>
            )}
          </div>
        )}

        <div className="flex items-center justify-between">
          <span className="text-sm text-slate-600 font-medium">Status:</span>
          {getStatusBadge(status)}
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
            Single-Use Registration Link
          </label>
          <div className="flex items-center gap-2">
            <input
              type="text"
              readOnly
              value={fullUrl}
              onClick={(e) => e.target.select()}
              className="w-full text-xs font-mono bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-slate-800 select-all focus:outline-hidden"
            />
            <Button
              type="button"
              variant={copied ? 'success' : 'secondary'}
              onClick={handleCopy}
              className="shrink-0"
            >
              {copied ? 'Copied!' : 'Copy'}
            </Button>
          </div>
          <p className="mt-1.5 text-xs text-slate-500">
            Share this secure link directly. It expires in 24 hours and can only be used once.
          </p>
        </div>

        <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-100">
          {onRegenerate && status !== 'ACCEPTED' && (
            <Button
              type="button"
              variant="secondary"
              onClick={handleRegenerateClick}
              disabled={regenerating}
            >
              {regenerating ? 'Regenerating...' : 'Regenerate Link'}
            </Button>
          )}
          <Button type="button" onClick={onClose}>
            Done
          </Button>
        </div>
      </div>
    </Modal>
  )
}
