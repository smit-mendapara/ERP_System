import { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import holidaysApi from '../api/holidaysApi'
import { academicsApi } from '../../academics/api/academicsApi'

import HolidayListTab from '../components/HolidayListTab'
import HolidayCalendarTab from '../components/HolidayCalendarTab'
import HolidayCategoriesTab from '../components/HolidayCategoriesTab'
import HolidayFormModal from '../components/HolidayFormModal'
import CopyHolidaysModal from '../components/CopyHolidaysModal'

export default function HolidaysPage() {
  const { isSchoolAdmin } = useAuth()

  const [activeTab, setActiveTab] = useState('list') // 'list' | 'calendar' | 'categories'

  // Modals state
  const [isFormModalOpen, setIsFormModalOpen] = useState(false)
  const [selectedHoliday, setSelectedHoliday] = useState(null)
  const [prefilledDate, setPrefilledDate] = useState('')
  const [isCopyModalOpen, setIsCopyModalOpen] = useState(false)

  // Filters state
  const [filters, setFilters] = useState({
    academicYear: '',
    category: '',
    status: '',
    search: '',
    startDate: '',
    endDate: '',
  })

  // 1. Fetch Academic Years
  const { data: academicYears = [] } = useQuery({
    queryKey: ['academic-years'],
    queryFn: () => academicsApi.getAcademicYears(),
  })

  // Set default active academic year
  const activeYearId = useMemo(() => {
    if (filters.academicYear) return filters.academicYear
    const active = academicYears.find((y) => y.is_active) || academicYears[0]
    return active?.id || ''
  }, [academicYears, filters.academicYear])

  // 2. Fetch Holiday Categories
  const { data: categories = [], isLoading: isCategoriesLoading } = useQuery({
    queryKey: ['holiday-categories'],
    queryFn: () => holidaysApi.getCategories(),
  })

  // 3. Fetch Holidays List with filters
  const queryParams = useMemo(() => {
    const params = {}
    if (filters.academicYear || activeYearId) {
      params.academic_year = filters.academicYear || activeYearId
    }
    if (filters.category) params.category = filters.category
    if (filters.status) params.is_active = filters.status === 'active'
    if (filters.search) params.search = filters.search
    if (filters.startDate) params.start_date = filters.startDate
    if (filters.endDate) params.end_date = filters.endDate
    return params
  }, [filters, activeYearId])

  const { data: holidays = [], isLoading: isHolidaysLoading } = useQuery({
    queryKey: ['holidays', queryParams],
    queryFn: () => holidaysApi.getHolidays(queryParams),
  })

  const handleFilterChange = (key, value) => {
    setFilters((prev) => ({ ...prev, [key]: value }))
  }

  const handleOpenCreateModal = (dateStr = '') => {
    setSelectedHoliday(null)
    setPrefilledDate(dateStr)
    setIsFormModalOpen(true)
  }

  const handleEditHoliday = (holiday) => {
    setSelectedHoliday(holiday)
    setPrefilledDate('')
    setIsFormModalOpen(true)
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Holiday Master</h1>
          <p className="text-sm text-slate-500 mt-1">
            Manage school holidays, annual vacation breaks, and academic year calendar configurations.
          </p>
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center rounded-xl bg-slate-100 p-1 border border-slate-200">
          <button
            onClick={() => setActiveTab('list')}
            className={`flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg transition ${
              activeTab === 'list'
                ? 'bg-white text-indigo-700 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 10h16M4 14h16M4 18h16" />
            </svg>
            Holiday Directory
          </button>

          <button
            onClick={() => setActiveTab('calendar')}
            className={`flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg transition ${
              activeTab === 'calendar'
                ? 'bg-white text-indigo-700 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            Calendar View
          </button>

          <button
            onClick={() => setActiveTab('categories')}
            className={`flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg transition ${
              activeTab === 'categories'
                ? 'bg-white text-indigo-700 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
            </svg>
            Categories
          </button>
        </div>
      </div>

      {/* Tab Panels */}
      {activeTab === 'list' && (
        <HolidayListTab
          holidays={holidays}
          isLoading={isHolidaysLoading}
          academicYears={academicYears}
          categories={categories}
          filters={filters}
          onFilterChange={handleFilterChange}
          onOpenCreateModal={() => handleOpenCreateModal()}
          onOpenCopyModal={() => setIsCopyModalOpen(true)}
          onEditHoliday={handleEditHoliday}
          isSchoolAdmin={isSchoolAdmin}
        />
      )}

      {activeTab === 'calendar' && (
        <HolidayCalendarTab
          academicYears={academicYears}
          selectedYearId={filters.academicYear || activeYearId}
          onSelectYear={(yearId) => handleFilterChange('academicYear', yearId)}
          onSelectHoliday={handleEditHoliday}
          onAddHolidayOnDate={(dateStr) => handleOpenCreateModal(dateStr)}
          isSchoolAdmin={isSchoolAdmin}
        />
      )}

      {activeTab === 'categories' && (
        <HolidayCategoriesTab
          categories={categories}
          isLoading={isCategoriesLoading}
          isSchoolAdmin={isSchoolAdmin}
        />
      )}

      {/* Modals */}
      {isFormModalOpen && (
        <HolidayFormModal
          isOpen={isFormModalOpen}
          onClose={() => {
            setIsFormModalOpen(false)
            setSelectedHoliday(null)
            setPrefilledDate('')
          }}
          holiday={
            selectedHoliday ||
            (prefilledDate
              ? { start_date: prefilledDate, end_date: prefilledDate }
              : null)
          }
          academicYears={academicYears}
          categories={categories}
          defaultYearId={filters.academicYear || activeYearId}
        />
      )}

      {isCopyModalOpen && (
        <CopyHolidaysModal
          isOpen={isCopyModalOpen}
          onClose={() => setIsCopyModalOpen(false)}
          academicYears={academicYears}
          currentAcademicYearId={filters.academicYear || activeYearId}
        />
      )}
    </div>
  )
}

