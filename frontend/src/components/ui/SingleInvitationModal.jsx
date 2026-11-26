import { useState } from 'react'
import { AppModal } from '@/components/ui/AppModal'
import { AppButton } from '@/components/ui/AppButton'
import { AppBadge } from '@/components/ui/AppBadge'
import { Input } from '@/components/ui/input'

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
        return <AppBadge variant="success">Accepted</AppBadge>
      case 'PENDING':
        return <AppBadge variant="warning">Pending (24h validity)</AppBadge>
      case 'EXPIRED':
        return <AppBadge variant="danger">Expired</AppBadge>
      case 'REVOKED':
        return <AppBadge variant="neutral">Revoked</AppBadge>
      default:
        return <AppBadge variant="neutral">{st}</AppBadge>
    }
  }

  return (
    <AppModal isOpen={isOpen} onClose={onClose} title={title} maxWidth="max-w-md">
      <div className="space-y-4">
        {personName && (
          <div className="bg-muted/50 p-3 rounded-lg border border-border flex items-center justify-between">
            <div>
              <p className="text-xs text-muted-foreground uppercase font-semibold">{personLabel}</p>
              <p className="text-sm font-medium text-foreground">{personName}</p>
            </div>
            {identifier && (
              <span className="font-mono text-xs px-2 py-1 bg-background border border-border rounded text-foreground">
                {identifier}
              </span>
            )}
          </div>
        )}

        <div className="flex items-center justify-between">
          <span className="text-sm text-muted-foreground font-medium">Status:</span>
          {getStatusBadge(status)}
        </div>

        <div>
          <label className="block text-xs font-semibold text-foreground uppercase tracking-wider mb-1">
            Single-Use Registration Link
          </label>
          <div className="flex items-center gap-2">
            <Input
              type="text"
              readOnly
              value={fullUrl}
              onClick={(e) => e.target.select()}
              className="w-full text-xs font-mono bg-muted/50 rounded-md select-all"
            />
            <AppButton
              type="button"
              variant={copied ? 'success' : 'secondary'}
              onClick={handleCopy}
              className="shrink-0"
            >
              {copied ? 'Copied!' : 'Copy'}
            </AppButton>
          </div>
          <p className="mt-1.5 text-xs text-muted-foreground">
            Share this secure link directly. It expires in 24 hours and can only be used once.
          </p>
        </div>

        <div className="flex items-center justify-end gap-2 pt-3 border-t border-border">
          {onRegenerate && status !== 'ACCEPTED' && (
            <AppButton
              type="button"
              variant="secondary"
              onClick={handleRegenerateClick}
              disabled={regenerating}
            >
              {regenerating ? 'Regenerating...' : 'Regenerate Link'}
            </AppButton>
          )}
          <AppButton type="button" onClick={onClose}>
            Done
          </AppButton>
        </div>
      </div>
    </AppModal>
  )
}
