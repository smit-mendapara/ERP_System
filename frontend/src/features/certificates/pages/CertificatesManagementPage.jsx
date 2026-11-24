import { useState } from 'react'
import CertificateRegisterTab from '../components/CertificateRegisterTab'
import CertificateRequestsTab from '../components/CertificateRequestsTab'
import CertificateTemplateEditor from '../components/CertificateTemplateEditor'
import CertificateTypesTab from '../components/CertificateTypesTab'

export default function CertificatesManagementPage() {
  const [activeTab, setActiveTab] = useState('register')

  const tabs = [
    { id: 'register', label: 'Certificate Register' },
    { id: 'requests', label: 'Requests Review Queue' },
    { id: 'templates', label: 'Template Designer' },
    { id: 'types', label: 'Certificate Types & Rules' },
  ]

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Certificate Management</h1>
          <p className="text-sm text-slate-500 mt-1">
            Institutional certificate generation, auditable sequential register, HTML template versioning, and public verification.
          </p>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="border-b border-slate-200">
        <nav className="flex space-x-6">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`py-3 px-1 text-sm font-semibold border-b-2 transition ${
                activeTab === tab.id
                  ? 'border-indigo-600 text-indigo-600'
                  : 'border-transparent text-slate-500 hover:text-slate-700 hover:border-slate-300'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      <div>
        {activeTab === 'register' && <CertificateRegisterTab />}
        {activeTab === 'requests' && <CertificateRequestsTab />}
        {activeTab === 'templates' && <CertificateTemplateEditor />}
        {activeTab === 'types' && <CertificateTypesTab />}
      </div>
    </div>
  )
}
