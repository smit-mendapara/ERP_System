import { useState } from 'react'
import SchoolProfileForm from '../components/SchoolProfileForm'
import WorkingDaysManager from '../components/WorkingDaysManager'
import AdmissionNumberConfigForm from '../components/AdmissionNumberConfigForm'
import RollNumberConfigForm from '../components/RollNumberConfigForm'
import CertificateTemplatesTab from '../components/CertificateTemplatesTab'

export function SchoolSettingsPage() {
  const [activeTab, setActiveTab] = useState('profile')

  const tabs = [
    { id: 'profile', label: 'School Profile' },
    { id: 'working-days', label: 'Weekly Working Days' },
    { id: 'admission-numbers', label: 'Admission Numbers' },
    { id: 'roll-numbers', label: 'Roll Numbers' },
    { id: 'certificate-templates', label: 'Certificate Templates' },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">School Settings</h1>
        <p className="text-sm text-slate-500 mt-1">
          Manage core institutional profile, working days, automated numbering, and certificate templates.
        </p>
      </div>

      <div className="border-b border-slate-200">
        <nav className="flex space-x-6 overflow-x-auto" aria-label="Tabs">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-indigo-600 text-indigo-600 font-semibold'
                  : 'border-transparent text-slate-500 hover:text-slate-700 hover:border-slate-300'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-xs">
        {activeTab === 'profile' && <SchoolProfileForm />}
        {activeTab === 'working-days' && <WorkingDaysManager />}
        {activeTab === 'admission-numbers' && <AdmissionNumberConfigForm />}
        {activeTab === 'roll-numbers' && <RollNumberConfigForm />}
        {activeTab === 'certificate-templates' && <CertificateTemplatesTab />}
      </div>
    </div>
  )
}

export default SchoolSettingsPage


