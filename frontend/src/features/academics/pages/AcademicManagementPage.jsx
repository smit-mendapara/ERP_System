import React, { useState } from 'react'
import AcademicYearsTab from '../components/AcademicYearsTab'
import AcademicTermsTab from '../components/AcademicTermsTab'
import ClassGradesTab from '../components/ClassGradesTab'
import SectionsTab from '../components/SectionsTab'
import SubjectsTab from '../components/SubjectsTab'

export function AcademicManagementPage() {
  const [activeTab, setActiveTab] = useState('years')

  const tabs = [
    { id: 'years', label: '1. Academic Years' },
    { id: 'terms', label: '2. Academic Terms' },
    { id: 'classes', label: '3. Classes / Grades' },
    { id: 'sections', label: '4. Sections' },
    { id: 'subjects', label: '5. Subjects & Curriculum' },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Academic Hierarchy Management</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Configure academic year sessions, examination terms, grade standards, section allocations, and subject curriculum.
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
        {activeTab === 'years' && <AcademicYearsTab />}
        {activeTab === 'terms' && <AcademicTermsTab />}
        {activeTab === 'classes' && <ClassGradesTab />}
        {activeTab === 'sections' && <SectionsTab />}
        {activeTab === 'subjects' && <SubjectsTab />}
      </div>
    </div>
  )
}

export default AcademicManagementPage

