import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { certificatesApi } from '../api/certificatesApi'
import Badge from '@/components/ui/AppBadge'
import FullPageCertificatePreview from './FullPageCertificatePreview'

import AppSelect from '@/components/ui/AppSelect'
const PLACEHOLDERS = [
  { group: 'Student', tokens: ['student.full_name', 'student.first_name', 'student.last_name', 'student.admission_number', 'student.date_of_birth', 'student.gender', 'student.blood_group'] },
  { group: 'Enrolment', tokens: ['enrolment.class_name', 'enrolment.section_name', 'enrolment.roll_number', 'enrolment.academic_year'] },
  { group: 'School', tokens: ['school.name', 'school.address', 'school.contact_number', 'school.email', 'school.website'] },
  { group: 'Certificate', tokens: ['certificate.number', 'certificate.issue_date', 'certificate.valid_until', 'certificate.verification_code', 'certificate.verification_url', 'certificate.qr_code_data_uri'] },
]

export default function CertificateTemplateEditor() {
  const queryClient = useQueryClient()
  const [selectedTypeId, setSelectedTypeId] = useState('')
  const [htmlContent, setHtmlContent] = useState('')
  const [versionNote, setVersionNote] = useState('')
  const [previewHtml, setPreviewHtml] = useState('')
  const [previewError, setPreviewError] = useState('')
  const [isFullPageOpen, setIsFullPageOpen] = useState(false)
  const [feedback, setFeedback] = useState({ error: '', success: '' })

  const { data: types = [] } = useQuery({
    queryKey: ['certificate-types'],
    queryFn: () => certificatesApi.getCertificateTypes(),
  })

  const { data: templates = [] } = useQuery({
    queryKey: ['certificate-templates', selectedTypeId],
    queryFn: () => certificatesApi.getTemplates({ certificate_type: selectedTypeId }),
    enabled: Boolean(selectedTypeId),
  })

  // Select first type on initial load
  useEffect(() => {
    if (types.length > 0 && !selectedTypeId) {
      setSelectedTypeId(types[0].id)
    }
  }, [types, selectedTypeId])

  const activeTemplate = templates.find((t) => t.is_active) || templates[0]

  useEffect(() => {
    if (activeTemplate?.latest_version?.html_content) {
      setHtmlContent(activeTemplate.latest_version.html_content)
    } else {
      setHtmlContent('')
    }
  }, [activeTemplate])

  const previewMutation = useMutation({
    mutationFn: (data) => certificatesApi.previewTemplate(data),
    onSuccess: (data) => {
      setPreviewHtml(data.rendered_html)
      setPreviewError('')
    },
    onError: (err) => {
      setPreviewError(err.response?.data?.detail || 'Failed to render live preview.')
    },
  })

  const saveVersionMutation = useMutation({
    mutationFn: ({ templateId, data }) => certificatesApi.createTemplateVersion(templateId, data),
    onSuccess: () => {
      queryClient.invalidateQueries(['certificate-templates'])
      setVersionNote('')
      setFeedback({ error: '', success: 'New template version saved successfully!' })
      setTimeout(() => setFeedback({ error: '', success: '' }), 3500)
    },
    onError: (err) => {
      setFeedback({ error: err.response?.data?.detail || 'Failed to save new version.', success: '' })
    },
  })

  const currentType = types.find((t) => t.id === selectedTypeId)

  // Generate live preview on HTML change (debounce)
  useEffect(() => {
    if (!htmlContent) return
    const timer = setTimeout(() => {
      previewMutation.mutate({
        certificate_type_code: currentType?.code || 'TC',
        html_content: htmlContent,
      })
    }, 400)
    return () => clearTimeout(timer)
  }, [htmlContent, currentType])

  const handleInsertToken = (token) => {
    const placeholder = `{{ ${token} }}`
    setHtmlContent((prev) => prev + placeholder)
  }

  const handleSaveVersion = (e) => {
    e.preventDefault()
    if (!activeTemplate) return
    saveVersionMutation.mutate({
      templateId: activeTemplate.id,
      data: {
        html_content: htmlContent,
        note: versionNote || 'Updated template layout',
      },
    })
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-lg font-bold text-foreground">Certificate Template Designer</h3>
          <p className="text-sm text-muted-foreground">
            Jinja2-powered HTML template designer with versioning and live visual preview.
          </p>
        </div>

        {/* Certificate Type Selector */}
        <div className="flex items-center space-x-2">
          <label className="text-xs font-semibold text-muted-foreground">Certificate Type:</label>
          <AppSelect
            value={selectedTypeId}
            onChange={(e) => setSelectedTypeId(e.target.value)}
            className="px-3 py-2 text-sm font-semibold border border-border bg-background rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
          >
            {types.map((t) => (
              <option key={t.id} value={t.id}>
                {t.display_name} ({t.code})
              </option>
            ))}
          </AppSelect>
        </div>
      </div>

      {feedback.success && (
        <div className="p-4 bg-primary/10 border border-primary/30 text-primary text-sm rounded-xl">
          {feedback.success}
        </div>
      )}
      {feedback.error && (
        <div className="p-4 bg-rose-50 border border-rose-200 text-rose-800 text-sm rounded-xl">
          {feedback.error}
        </div>
      )}

      {/* Editor & Preview Split View */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Editor & Placeholder Picker */}
        <div className="lg:col-span-7 space-y-4">
          {/* Placeholder Picker Panel */}
          <div className="bg-background border border-border rounded-2xl p-4 shadow-xs">
            <h4 className="text-xs font-bold text-foreground uppercase tracking-wider mb-2">
              Insert Dynamic Placeholders
            </h4>
            <div className="space-y-2">
              {PLACEHOLDERS.map((group) => (
                <div key={group.group} className="flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] font-semibold text-muted-foreground w-20">{group.group}:</span>
                  {group.tokens.map((token) => (
                    <button
                      key={token}
                      type="button"
                      onClick={() => handleInsertToken(token)}
                      className="text-[11px] font-mono px-2 py-0.5 bg-muted hover:bg-primary/10 hover:text-primary text-foreground rounded-md transition"
                      title={`Click to append {{ ${token} }}`}
                    >
                      {token}
                    </button>
                  ))}
                </div>
              ))}
              {currentType?.requires_inputs?.length > 0 && (
                <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t border-border">
                  <span className="text-[11px] font-semibold text-indigo-500 w-20">Custom:</span>
                  {currentType.requires_inputs.map((inp) => (
                    <button
                      key={inp}
                      type="button"
                      onClick={() => handleInsertToken(`custom.${inp}`)}
                      className="text-[11px] font-mono px-2 py-0.5 bg-primary/10 text-primary hover:bg-primary/15 rounded-md transition"
                      title={`Click to append {{ custom.${inp} }}`}
                    >
                      custom.{inp}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* HTML Code Editor */}
          <div className="bg-background border border-border rounded-2xl p-4 shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold text-foreground">HTML Template Source</span>
              {activeTemplate?.latest_version && (
                <Badge variant="neutral">
                  Version {activeTemplate.latest_version.version_number}
                </Badge>
              )}
            </div>
            <textarea
              rows={20}
              value={htmlContent}
              onChange={(e) => setHtmlContent(e.target.value)}
              className="w-full font-mono text-xs p-3 border border-border rounded-xl bg-slate-900 text-slate-100 focus:ring-2 focus:ring-ring focus:outline-hidden leading-relaxed custom-scrollbar"
              placeholder="Paste or write HTML certificate template..."
            />

            {/* Save Version Form */}
            <form onSubmit={handleSaveVersion} className="mt-4 pt-4 border-t border-border flex items-center gap-3">
              <input
                type="text"
                placeholder="Version change notes (e.g. Added QR footer)"
                value={versionNote}
                onChange={(e) => setVersionNote(e.target.value)}
                className="flex-1 px-3 py-2 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring focus:outline-hidden"
              />
              <button
                type="submit"
                disabled={saveVersionMutation.isLoading || !activeTemplate}
                className="px-4 py-2 text-xs font-semibold text-white bg-primary hover:bg-primary/90 rounded-xl transition shrink-0"
              >
                {saveVersionMutation.isLoading ? 'Saving...' : 'Save New Version'}
              </button>
            </form>
          </div>
        </div>

        {/* Right Column: Live Visual Preview */}
        <div className="lg:col-span-5 space-y-4">
          <div className="bg-background border border-border rounded-2xl p-4 shadow-xs">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h4 className="text-xs font-bold text-foreground uppercase tracking-wider">
                  Live Render Preview
                </h4>
                <span className="text-[11px] text-muted-foreground">Sample Student Context</span>
              </div>
              <button
                type="button"
                onClick={() => setIsFullPageOpen(true)}
                className="px-3 py-1 text-xs font-semibold text-primary bg-primary/10 hover:bg-primary/15 rounded-lg transition flex items-center space-x-1"
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4" />
                </svg>
                <span>Full Page Preview</span>
              </button>
            </div>

            {previewError ? (
              <div className="p-4 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-xl">
                <strong>Rendering Error:</strong> {previewError}
              </div>
            ) : (
              <div className="border border-border rounded-xl overflow-hidden bg-muted/50 aspect-7/10">
                <iframe
                  title="Certificate Preview"
                  srcDoc={previewHtml}
                  className="w-full h-full border-0 bg-background"
                />
              </div>
            )}
          </div>
        </div>
      </div>

      <FullPageCertificatePreview
        isOpen={isFullPageOpen}
        onClose={() => setIsFullPageOpen(false)}
        renderedHtml={previewHtml}
      />
    </div>
  )
}
