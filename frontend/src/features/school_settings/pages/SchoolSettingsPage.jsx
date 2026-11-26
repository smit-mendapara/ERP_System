import { useState } from 'react'
import SchoolProfileForm from '../components/SchoolProfileForm'
import WorkingDaysManager from '../components/WorkingDaysManager'
import AdmissionNumberConfigForm from '../components/AdmissionNumberConfigForm'
import RollNumberConfigForm from '../components/RollNumberConfigForm'

export function SchoolSettingsPage() {
  const [activeTab, setActiveTab] = useState('profile')

  const tabs = [
    { id: 'profile', label: 'School Profile' },
    { id: 'working-days', label: 'Weekly Working Days' },
    { id: 'admission-numbers', label: 'Admission Numbers' },
    { id: 'roll-numbers', label: 'Roll Numbers' },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">School Settings</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Manage core institutional profile, working days, and automated numbering configurations.
        </p>
      </div>

      <div className="border-b border-border">
        <nav className="flex space-x-6 overflow-x-auto" aria-label="Tabs">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-primary text-primary font-semibold'
                  : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      <div className="bg-background p-6 rounded-xl border border-border shadow-xs">
        {activeTab === 'profile' && <SchoolProfileForm />}
        {activeTab === 'working-days' && <WorkingDaysManager />}
        {activeTab === 'admission-numbers' && <AdmissionNumberConfigForm />}
        {activeTab === 'roll-numbers' && <RollNumberConfigForm />}
      </div>
    </div>
  )
}

export default SchoolSettingsPage



