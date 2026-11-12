import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { schoolSettingsApi } from '../api/schoolSettingsApi'

export function CertificateTemplatesTab() {
  const queryClient = useQueryClient()
  const [selectedType, setSelectedType] = useState('ALL')
  const [editingTemplate, setEditingTemplate] = useState(null)
  const [previewData, setPreviewData] = useState(null)
  const [isPreviewOpen, setIsPreviewOpen] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  // Fetch templates
  const { data: templates = [], isLoading, isError } = useQuery({
    queryKey: ['certificate-templates'],
    queryFn: () => schoolSettingsApi.getCertificateTemplates(),
  })

  // Fetch supported placeholders
  const { data: placeholdersData } = useQuery({
    queryKey: ['certificate-placeholders'],
    queryFn: schoolSettingsApi.getCertificatePlaceholders,
  })

  const placeholders = placeholdersData?.placeholders || []

  // Activate Mutation
  const activateMutation = useMutation({
    mutationFn: (id) => schoolSettingsApi.activateCertificateTemplate(id),
    onSuccess: () => {
      queryClient.invalidateQueries(['certificate-templates'])
      setSuccessMessage('Template activated successfully.')
      setTimeout(() => setSuccessMessage(''), 3000)
    },
    onError: (err) => {
      setErrorMessage(err.response?.data?.detail || 'Failed to activate template.')
    },
  })

  // Save / Update Mutation
  const saveMutation = useMutation({
    mutationFn: ({ id, data }) => {
      if (id) {
        return schoolSettingsApi.updateCertificateTemplate(id, data)
      }
      return schoolSettingsApi.createCertificateTemplate(data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['certificate-templates'])
      setEditingTemplate(null)
      setSuccessMessage('Certificate template saved successfully.')
      setTimeout(() => setSuccessMessage(''), 3000)
    },
    onError: (err) => {
      const resp = err.response?.data
      if (resp) {
        const first = Object.values(resp)[0]
        setErrorMessage(Array.isArray(first) ? first[0] : String(first))
      } else {
        setErrorMessage('Failed to save certificate template.')
      }
    },
  })

  // Preview Mutation
  const previewMutation = useMutation({
    mutationFn: (id) => schoolSettingsApi.previewCertificateTemplate(id),
    onSuccess: (data) => {
      setPreviewData(data)
      setIsPreviewOpen(true)
    },
    onError: () => {
      setErrorMessage('Failed to generate template preview.')
    },
  })

  const templateList = Array.isArray(templates)
    ? templates
    : Array.isArray(templates?.results)
      ? templates.results
      : []

  const filteredTemplates = templateList.filter((t) => {
    if (selectedType === 'ALL') return true
    return t.certificate_type === selectedType
  })

  const handleEdit = (tmpl) => {
    setErrorMessage('')
    setEditingTemplate({
      id: tmpl.id,
      certificate_type: tmpl.certificate_type,
      title: tmpl.title,
      heading: tmpl.heading,
      subheading: tmpl.subheading || '',
      body_content: tmpl.body_content,
      footer_content: tmpl.footer_content || '',
      signature_title: tmpl.signature_title,
      include_school_logo: tmpl.include_school_logo,
      is_active: tmpl.is_active,
    })
  }

  const handleInsertPlaceholder = (token) => {
    if (!editingTemplate) return
    setEditingTemplate((prev) => ({
      ...prev,
      body_content: prev.body_content + ' ' + token + ' ',
    }))
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Certificate Templates</h2>
          <p className="text-sm text-slate-500 mt-1">
            Manage customizable templates for Transfer, Bonafide, and Conduct certificates with dynamic student placeholders.
          </p>
        </div>

        <button
          onClick={() => {
            setErrorMessage('')
            setEditingTemplate({
              id: null,
              certificate_type: 'BONAFIDE_CERTIFICATE',
              title: 'New Certificate Template',
              heading: 'CERTIFICATE',
              subheading: 'To Whomsoever It May Concern',
              body_content: 'This is to certify that {{ student_name }} (Admission No. {{ admission_number }}) is a student of {{ school_name }}.',
              footer_content: 'Issued on {{ issue_date }}.',
              signature_title: 'Principal',
              include_school_logo: true,
              is_active: true,
            })
          }}
          className="inline-flex items-center gap-1.5 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-medium transition cursor-pointer self-start sm:self-auto"
        >
          <span>+ Create Template</span>
        </button>
      </div>

      {successMessage && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-sm">
          {successMessage}
        </div>
      )}

      {errorMessage && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg text-sm">
          {errorMessage}
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex gap-2 border-b border-slate-200 pb-2">
        {['ALL', 'TRANSFER_CERTIFICATE', 'BONAFIDE_CERTIFICATE', 'CONDUCT_CERTIFICATE'].map((type) => (
          <button
            key={type}
            onClick={() => setSelectedType(type)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer transition ${
              selectedType === type
                ? 'bg-indigo-50 text-indigo-700 font-semibold'
                : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100'
            }`}
          >
            {type === 'ALL'
              ? 'All Types'
              : type === 'TRANSFER_CERTIFICATE'
              ? 'Transfer'
              : type === 'BONAFIDE_CERTIFICATE'
              ? 'Bonafide'
              : 'Conduct'}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="p-12 text-center text-slate-500">Loading certificate templates...</div>
      ) : isError ? (
        <div className="p-12 text-center text-rose-500">Failed to load certificate templates.</div>
      ) : filteredTemplates.length === 0 ? (
        <div className="p-12 text-center text-slate-500 bg-slate-50 rounded-xl border border-dashed border-slate-300">
          No certificate templates found.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredTemplates.map((template) => (
            <div
              key={template.id}
              className={`rounded-xl border p-5 flex flex-col justify-between transition ${
                template.is_active
                  ? 'border-indigo-300 bg-indigo-50/20 shadow-xs ring-1 ring-indigo-200'
                  : 'border-slate-200 bg-white hover:border-slate-300'
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-100 text-slate-700">
                    {template.certificate_type_display}
                  </span>
                  {template.is_active ? (
                    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                      Active
                    </span>
                  ) : (
                    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-slate-100 text-slate-500">
                      Archived
                    </span>
                  )}
                </div>

                <h3 className="text-base font-bold text-slate-900">{template.title}</h3>
                <p className="text-xs text-slate-500 mt-0.5">Version {template.version}</p>

                <div className="mt-3 p-3 bg-slate-50 rounded-lg border border-slate-100 text-xs text-slate-600 line-clamp-3 font-mono">
                  {template.body_content}
                </div>
              </div>

              <div className="mt-4 pt-4 border-t border-slate-100 flex items-center justify-between gap-2">
                <div className="flex gap-2">
                  <button
                    onClick={() => previewMutation.mutate(template.id)}
                    className="text-xs font-medium text-slate-600 hover:text-slate-900 cursor-pointer"
                  >
                    Preview
                  </button>
                  <span className="text-slate-300">•</span>
                  <button
                    onClick={() => handleEdit(template)}
                    className="text-xs font-medium text-indigo-600 hover:text-indigo-800 cursor-pointer"
                  >
                    Edit
                  </button>
                </div>

                {!template.is_active && (
                  <button
                    onClick={() => activateMutation.mutate(template.id)}
                    disabled={activateMutation.isPending}
                    className="text-xs font-medium text-emerald-600 hover:text-emerald-700 cursor-pointer"
                  >
                    Set as Active
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Edit / Create Template Modal */}
      {editingTemplate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4 overflow-y-auto">
          <div className="bg-white rounded-2xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-5">
            <div className="flex items-center justify-between border-b border-slate-200 pb-4">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  {editingTemplate.id ? 'Edit Certificate Template' : 'Create Certificate Template'}
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Customize heading, dynamic placeholders, and body content for PDF issuance.
                </p>
              </div>
              <button
                onClick={() => setEditingTemplate(null)}
                className="text-slate-400 hover:text-slate-600 text-xl font-bold cursor-pointer"
              >
                &times;
              </button>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault()
                saveMutation.mutate({
                  id: editingTemplate.id,
                  data: editingTemplate,
                })
              }}
              className="space-y-4"
            >
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Certificate Type
                  </label>
                  <select
                    value={editingTemplate.certificate_type}
                    disabled={!!editingTemplate.id}
                    onChange={(e) =>
                      setEditingTemplate((prev) => ({ ...prev, certificate_type: e.target.value }))
                    }
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
                  >
                    <option value="TRANSFER_CERTIFICATE">Transfer Certificate</option>
                    <option value="BONAFIDE_CERTIFICATE">Bonafide Certificate</option>
                    <option value="CONDUCT_CERTIFICATE">Conduct Certificate</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Template Title <span className="text-rose-500">*</span>
                  </label>
                  <input
                    type="text"
                    required
                    value={editingTemplate.title}
                    onChange={(e) =>
                      setEditingTemplate((prev) => ({ ...prev, title: e.target.value }))
                    }
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Certificate Heading <span className="text-rose-500">*</span>
                  </label>
                  <input
                    type="text"
                    required
                    value={editingTemplate.heading}
                    onChange={(e) =>
                      setEditingTemplate((prev) => ({ ...prev, heading: e.target.value }))
                    }
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Subheading (Optional)
                  </label>
                  <input
                    type="text"
                    value={editingTemplate.subheading}
                    onChange={(e) =>
                      setEditingTemplate((prev) => ({ ...prev, subheading: e.target.value }))
                    }
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              {/* Dynamic Placeholders Helpers */}
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Insert Dynamic Placeholder:
                </label>
                <div className="flex flex-wrap gap-1.5 p-2 bg-slate-50 border border-slate-200 rounded-lg max-h-24 overflow-y-auto">
                  {placeholders.map((p) => (
                    <button
                      key={p.key}
                      type="button"
                      onClick={() => handleInsertPlaceholder(p.token)}
                      title={p.description}
                      className="px-2 py-0.5 bg-white border border-slate-300 hover:border-indigo-500 hover:bg-indigo-50 text-indigo-700 rounded text-xs font-mono cursor-pointer transition"
                    >
                      {p.token}
                    </button>
                  ))}
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  Click any placeholder to append it into the body text below.
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Body Content <span className="text-rose-500">*</span>
                </label>
                <textarea
                  rows={6}
                  required
                  value={editingTemplate.body_content}
                  onChange={(e) =>
                    setEditingTemplate((prev) => ({ ...prev, body_content: e.target.value }))
                  }
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm font-mono focus:ring-2 focus:ring-indigo-500"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Signature Title
                  </label>
                  <input
                    type="text"
                    value={editingTemplate.signature_title}
                    onChange={(e) =>
                      setEditingTemplate((prev) => ({ ...prev, signature_title: e.target.value }))
                    }
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                    Footer Content
                  </label>
                  <input
                    type="text"
                    value={editingTemplate.footer_content}
                    onChange={(e) =>
                      setEditingTemplate((prev) => ({ ...prev, footer_content: e.target.value }))
                    }
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div className="flex items-center gap-6 pt-2">
                <label className="flex items-center gap-2 cursor-pointer text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={editingTemplate.include_school_logo}
                    onChange={(e) =>
                      setEditingTemplate((prev) => ({
                        ...prev,
                        include_school_logo: e.target.checked,
                      }))
                    }
                    className="rounded text-indigo-600 focus:ring-indigo-500"
                  />
                  Include School Logo in Header
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={editingTemplate.is_active}
                    onChange={(e) =>
                      setEditingTemplate((prev) => ({
                        ...prev,
                        is_active: e.target.checked,
                      }))
                    }
                    className="rounded text-indigo-600 focus:ring-indigo-500"
                  />
                  Set as Active Template
                </label>
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-200">
                <button
                  type="button"
                  onClick={() => setEditingTemplate(null)}
                  className="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saveMutation.isPending}
                  className="px-5 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-medium cursor-pointer disabled:opacity-50"
                >
                  {saveMutation.isPending ? 'Saving...' : 'Save Template'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Preview Modal */}
      {isPreviewOpen && previewData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full p-8 space-y-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b pb-4">
              <div>
                <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-100 text-indigo-800">
                  Simulated Certificate Preview
                </span>
                <h3 className="text-lg font-bold text-slate-900 mt-1">{previewData.title}</h3>
              </div>
              <button
                onClick={() => setIsPreviewOpen(false)}
                className="text-slate-400 hover:text-slate-600 text-2xl font-bold cursor-pointer"
              >
                &times;
              </button>
            </div>

            {/* Certificate Paper Simulation */}
            <div className="border-4 border-double border-slate-300 rounded-xl p-8 bg-amber-50/10 space-y-6 font-serif">
              <div className="text-center space-y-1">
                <h1 className="text-2xl font-bold text-slate-900 tracking-wide">
                  {previewData.heading}
                </h1>
                {previewData.subheading && (
                  <p className="text-xs text-slate-500 italic">{previewData.subheading}</p>
                )}
              </div>

              <div className="flex justify-between text-xs text-slate-500 border-b border-slate-200 pb-2">
                <span>Issue Date: {new Date().toISOString().split('T')[0]}</span>
                <span>Ref No: CERT-2026-PREVIEW</span>
              </div>

              <div className="text-sm text-slate-800 leading-relaxed whitespace-pre-line text-justify">
                {previewData.body_content}
              </div>

              <div className="flex justify-between items-end pt-8">
                <div className="text-xs text-slate-400">
                  {previewData.footer_content}
                </div>
                <div className="text-center">
                  <div className="w-32 border-b border-slate-400 mb-1" />
                  <div className="text-xs font-bold text-slate-800">{previewData.signature_title}</div>
                </div>
              </div>
            </div>

            <div className="flex justify-end">
              <button
                onClick={() => setIsPreviewOpen(false)}
                className="px-5 py-2 bg-slate-800 hover:bg-slate-900 text-white rounded-lg text-sm font-medium cursor-pointer"
              >
                Close Preview
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default CertificateTemplatesTab
