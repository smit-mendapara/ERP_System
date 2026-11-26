import { useEffect, useRef, useState } from 'react'
import { certificatesApi } from '../api/certificatesApi'
import Badge from '@/components/ui/AppBadge'

export default function FullPageCertificatePreview({
  isOpen,
  onClose,
  renderedHtml,
  certificate,
  onCancel,
  onReissue,
}) {
  const iframeRef = useRef(null)
  const [zoom, setZoom] = useState(100)

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && isOpen) {
        onClose()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isOpen, onClose])

  const handlePrint = () => {
    if (iframeRef.current && iframeRef.current.contentWindow) {
      iframeRef.current.contentWindow.focus()
      iframeRef.current.contentWindow.print()
    }
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-slate-900/95 backdrop-blur-md text-white animate-in fade-in duration-200">
      {/* Top Floating Control Bar */}
      <header className="h-16 shrink-0 bg-slate-900 border-b border-slate-800 px-6 flex items-center justify-between shadow-lg">
        {/* Document Info */}
        <div className="flex items-center space-x-4 min-w-0">
          <div className="h-9 w-9 rounded-xl bg-primary text-white flex items-center justify-center font-bold shrink-0">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <div className="truncate">
            <div className="flex items-center space-x-2">
              <h2 className="text-base font-bold text-white tracking-tight truncate">
                {certificate?.number || 'Certificate Preview'}
              </h2>
              {certificate && (
                <Badge variant={certificate.status === 'ISSUED' ? (certificate.is_expired ? 'warning' : 'success') : 'danger'}>
                  {certificate.status === 'ISSUED' ? (certificate.is_expired ? 'Expired' : 'Valid & Attested') : 'Cancelled'}
                </Badge>
              )}
            </div>
            <p className="text-xs text-muted-foreground truncate">
              {certificate ? `${certificate.certificate_type_name} • Student: ${certificate.student_name} (${certificate.admission_number})` : 'Live Rendered Full Page View'}
            </p>
          </div>
        </div>

        {/* Center: Zoom Controls */}
        <div className="hidden md:flex items-center space-x-2 bg-slate-800/80 px-3 py-1.5 rounded-xl border border-slate-700">
          <button
            type="button"
            onClick={() => setZoom((prev) => Math.max(50, prev - 15))}
            className="text-muted-foreground hover:text-white p-1 text-xs font-bold"
            title="Zoom Out"
          >
            -
          </button>
          <span className="text-xs font-mono font-medium text-slate-200 w-12 text-center">
            {zoom}%
          </span>
          <button
            type="button"
            onClick={() => setZoom((prev) => Math.min(150, prev + 15))}
            className="text-muted-foreground hover:text-white p-1 text-xs font-bold"
            title="Zoom In"
          >
            +
          </button>
          <button
            type="button"
            onClick={() => setZoom(100)}
            className="text-[11px] text-muted-foreground hover:text-indigo-400 ml-1 px-1.5 py-0.5 rounded"
          >
            Reset
          </button>
        </div>

        {/* Right Action Tools */}
        <div className="flex items-center space-x-3">
          <button
            type="button"
            onClick={handlePrint}
            className="px-3.5 py-2 text-xs font-semibold text-slate-200 bg-slate-800 hover:bg-slate-700 rounded-xl transition flex items-center space-x-1.5 border border-slate-700"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
            </svg>
            <span>Print</span>
          </button>

          {certificate && (
            <button
              type="button"
              onClick={() => certificatesApi.downloadCertificatePdf(certificate.id, certificate.number)}
              className="px-3.5 py-2 text-xs font-semibold text-white bg-primary hover:bg-indigo-500 rounded-xl transition flex items-center space-x-1.5 shadow-sm"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              <span>Download PDF</span>
            </button>
          )}

          {certificate?.status === 'ISSUED' && !certificate.is_expired && onCancel && (
            <button
              type="button"
              onClick={onCancel}
              className="px-3 py-2 text-xs font-semibold text-rose-300 bg-rose-950/40 hover:bg-rose-900/60 border border-rose-800/60 rounded-xl transition"
            >
              Cancel
            </button>
          )}

          {certificate?.status === 'ISSUED' && certificate.is_expired && onReissue && (
            <button
              type="button"
              onClick={onReissue}
              className="px-3 py-2 text-xs font-semibold text-amber-300 bg-amber-950/40 hover:bg-amber-900/60 border border-amber-800/60 rounded-xl transition"
            >
              Re-issue
            </button>
          )}

          {/* Close Button */}
          <button
            type="button"
            onClick={onClose}
            className="p-2 text-muted-foreground hover:text-white hover:bg-slate-800 rounded-xl transition ml-2"
            title="Close Preview (Esc)"
          >
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </header>

      {/* Main Full-Page Document Area */}
      <main className="flex-1 min-h-0 overflow-y-auto p-4 sm:p-8 flex justify-center items-start custom-scrollbar">
        <div
          style={{
            transform: `scale(${zoom / 100})`,
            transformOrigin: 'top center',
            transition: 'transform 0.15s ease-out',
          }}
          className="w-full max-w-[850px] min-h-[1100px] bg-background rounded-md shadow-2xl overflow-hidden border border-slate-700/50 my-2"
        >
          <iframe
            ref={iframeRef}
            title="Official Attested Certificate"
            srcDoc={renderedHtml}
            className="w-full min-h-[1100px] h-full border-0 bg-background"
          />
        </div>
      </main>
    </div>
  )
}
