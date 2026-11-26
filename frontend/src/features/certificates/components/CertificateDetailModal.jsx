import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import FullPageCertificatePreview from './FullPageCertificatePreview'

export default function CertificateDetailModal({ certificateId, onClose }) {
  const queryClient = useQueryClient()
  const [cancelModalOpen, setCancelModalOpen] = useState(false)
  const [cancelReason, setCancelReason] = useState('')
  const [reissueModalOpen, setReissueModalOpen] = useState(false)
  const [reissueInputs, setReissueInputs] = useState({})
  const [feedback, setFeedback] = useState({ error: '', success: '' })

  const { data: cert } = useQuery({
    queryKey: ['certificate-detail', certificateId],
    queryFn: () => certificatesApi.getCertificate(certificateId),
    enabled: Boolean(certificateId),
  })

  const cancelMutation = useMutation({
    mutationFn: (reason) => certificatesApi.cancelCertificate(certificateId, reason),
    onSuccess: () => {
      queryClient.invalidateQueries(['certificates-register'])
      queryClient.invalidateQueries(['certificate-detail', certificateId])
      setCancelModalOpen(false)
      setCancelReason('')
      setFeedback({ error: '', success: 'Certificate cancelled successfully.' })
      setTimeout(() => setFeedback({ error: '', success: '' }), 3500)
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || 'Failed to cancel certificate.', success: '' })
    },
  })

  const reissueMutation = useMutation({
    mutationFn: (customInputs) => certificatesApi.reissueCertificate(certificateId, customInputs),
    onSuccess: () => {
      queryClient.invalidateQueries(['certificates-register'])
      setReissueModalOpen(false)
      onClose()
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || 'Failed to re-issue certificate.', success: '' })
    },
  })

  if (!certificateId) return null

  return (
    <>
      <FullPageCertificatePreview
        isOpen={Boolean(certificateId)}
        onClose={onClose}
        renderedHtml={cert?.rendered_html || ''}
        certificate={cert}
        onCancel={() => setCancelModalOpen(true)}
        onReissue={() => setReissueModalOpen(true)}
      />

      {/* Cancel Modal Dialog */}
      {cancelModalOpen && (
        <div className="fixed inset-0 z-60 flex items-center justify-center p-4 bg-slate-900/70 backdrop-blur-xs">
          <div className="bg-background rounded-2xl max-w-md w-full p-6 shadow-2xl border border-border">
            <h4 className="text-base font-bold text-foreground mb-1">Cancel Certificate</h4>
            <p className="text-xs text-muted-foreground mb-3">
              This permanently cancels {cert?.number} and flags it on the verification portal.
            </p>
            {feedback.error && (
              <div className="p-2.5 mb-3 bg-rose-50 text-rose-800 text-xs rounded-xl">
                {feedback.error}
              </div>
            )}
            <textarea
              rows={3}
              placeholder="Mandatory cancellation reason..."
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
              className="w-full p-2.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-rose-500 focus:outline-hidden"
              required
            />
            <div className="flex justify-end space-x-2 mt-4">
              <button
                type="button"
                onClick={() => setCancelModalOpen(false)}
                className="px-3 py-1.5 text-xs font-semibold text-muted-foreground hover:text-foreground"
              >
                Close
              </button>
              <button
                type="button"
                disabled={cancelMutation.isLoading || !cancelReason.trim()}
                onClick={() => cancelMutation.mutate(cancelReason)}
                className="px-4 py-1.5 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-700 rounded-xl transition"
              >
                {cancelMutation.isLoading ? 'Cancelling...' : 'Confirm Cancellation'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Reissue Modal Dialog */}
      {reissueModalOpen && (
        <div className="fixed inset-0 z-60 flex items-center justify-center p-4 bg-slate-900/70 backdrop-blur-xs">
          <div className="bg-background rounded-2xl max-w-md w-full p-6 shadow-2xl border border-border">
            <h4 className="text-base font-bold text-foreground mb-1">Re-issue Expired Certificate</h4>
            <p className="text-xs text-muted-foreground mb-3">
              Issues a fresh certificate linked to {cert?.number} with a new sequential number.
            </p>
            {feedback.error && (
              <div className="p-2.5 mb-3 bg-rose-50 text-rose-800 text-xs rounded-xl">
                {feedback.error}
              </div>
            )}
            <div className="flex justify-end space-x-2 mt-4">
              <button
                type="button"
                onClick={() => setReissueModalOpen(false)}
                className="px-3 py-1.5 text-xs font-semibold text-muted-foreground hover:text-foreground"
              >
                Close
              </button>
              <button
                type="button"
                disabled={reissueMutation.isLoading}
                onClick={() => reissueMutation.mutate(reissueInputs)}
                className="px-4 py-1.5 text-xs font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl transition"
              >
                {reissueMutation.isLoading ? 'Processing...' : 'Confirm Re-issue'}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
