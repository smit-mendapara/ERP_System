import { useState } from 'react'
import Modal from '@/components/ui/AppModal'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'

function CopyableLinkRow({ label, badgeText, linkPath }) {
  const [copied, setCopied] = useState(false)
  const fullUrl = linkPath?.startsWith('http')
    ? linkPath
    : `${window.location.origin}${linkPath}`

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(fullUrl)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      setCopied(false)
    }
  }

  return (
    <div className="p-3.5 rounded-xl border border-border bg-muted/50 space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-foreground">{label}</span>
        {badgeText && <Badge variant="warning">{badgeText}</Badge>}
      </div>
      <div className="flex items-center gap-2">
        <input
          type="text"
          readOnly
          value={fullUrl}
          onClick={(e) => e.target.select()}
          className="w-full text-xs font-mono bg-background border border-border rounded-lg p-2 text-foreground select-all focus:outline-hidden"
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
    </div>
  )
}

export default function StudentOnboardingLinksModal({
  isOpen,
  onClose,
  studentData,
}) {
  if (!studentData) return null

  const studentInv = studentData.student_invitation
  const guardianInv = studentData.guardian_invitation
  const guardianStatus = studentData.guardian_account_status

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Student & Guardian Onboarding Links"
      size="lg"
    >
      <div className="space-y-4">
        <div className="bg-primary/10 border border-primary/30 rounded-xl p-3.5 flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-primary uppercase">Student Onboarded</p>
            <p className="text-sm font-bold text-emerald-950">{studentData.full_name}</p>
          </div>
          <span className="font-mono text-xs px-2.5 py-1 bg-background border border-primary/30 rounded-lg text-primary font-semibold">
            {studentData.admission_number}
          </span>
        </div>

        {studentInv?.link && (
          <CopyableLinkRow
            label="1. Student Portal Account Creation Link"
            badgeText="24h Single-Use"
            linkPath={studentInv.link}
          />
        )}

        {guardianInv?.link ? (
          <CopyableLinkRow
            label={`2. Guardian Portal Account Creation Link (${guardianInv.guardian_name || 'Primary Guardian'})`}
            badgeText="24h Single-Use"
            linkPath={guardianInv.link}
          />
        ) : guardianStatus?.has_account ? (
          <div className="p-3.5 rounded-xl border border-primary/30 bg-primary/10 text-xs text-primary">
            <strong>2. Guardian Portal Account:</strong>{' '}
            {guardianStatus.guardian_name} already has an active portal account (
            <span className="font-mono font-semibold">@{guardianStatus.username}</span>). This student is
            automatically linked to their family portal—no new guardian credentials needed.
          </div>
        ) : (
          <div className="p-3.5 rounded-xl border border-border bg-muted/50 text-xs text-muted-foreground">
            No guardian invitation link was generated. You can generate one anytime from the Guardian dossier.
          </div>
        )}

        <p className="text-xs text-muted-foreground">
          Share each link securely with the student or parent. Both links are single-use and expire after 24 hours.
          You can also regenerate or revoke links later from the Student or Guardian detail pages.
        </p>

        <div className="flex justify-end pt-2 border-t border-border">
          <Button type="button" onClick={onClose}>
            Done &amp; Open Student Profile
          </Button>
        </div>
      </div>
    </Modal>
  )
}
