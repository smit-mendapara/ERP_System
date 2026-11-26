import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import { alumniApi } from '../api/alumniApi'
import AlumniRegisterTab from '../components/AlumniRegisterTab'
import AlumniBatchesTab from '../components/AlumniBatchesTab'
import AlumniReportsTab from '../components/AlumniReportsTab'

export default function AlumniManagementPage() {
  const { user } = useAuth()
  const [activeTab, setActiveTab] = useState('register')

  const roles = user?.roles || []
  const isPrincipal = roles.includes('Principal') && !roles.some((r) => ['School Admin', 'Admin'].includes(r))

  const { data: batches = [], refetch: refetchBatches } = useQuery({
    queryKey: ['alumni-batches-all'],
    queryFn: () => alumniApi.getBatches(),
  })

  const tabs = [
    { id: 'register', label: 'Alumni Directory' },
    { id: 'batches', label: 'Passing-Out Batches' },
    { id: 'reports', label: 'Reports & Analytics' },
  ]

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">Alumni Management</h1>
            {isPrincipal && (
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">
                Principal View (Read-Only)
              </span>
            )}
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Graduated cohort registers, single and bulk promotion workflows, and self-managed alumni portal.
          </p>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="border-b border-border">
        <nav className="flex space-x-6">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`py-3 px-1 text-sm font-semibold border-b-2 transition ${
                activeTab === tab.id
                  ? 'border-primary text-primary'
                  : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      <div>
        {activeTab === 'register' && (
          <AlumniRegisterTab
            batches={batches}
            isPrincipal={isPrincipal}
            onBatchesChanged={refetchBatches}
          />
        )}
        {activeTab === 'batches' && (
          <AlumniBatchesTab
            batches={batches}
            isPrincipal={isPrincipal}
            onBatchesChanged={refetchBatches}
          />
        )}
        {activeTab === 'reports' && <AlumniReportsTab />}
      </div>
    </div>
  )
}
