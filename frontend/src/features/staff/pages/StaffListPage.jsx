import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import staffApi from '../api/staffApi'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'
import AppPagination from '@/components/ui/AppPagination'
import TeacherAssignmentTab from '../components/TeacherAssignmentTab'
import DepartmentDesignationTab from '../components/DepartmentDesignationTab'
import StaffCategoryTab from '../components/StaffCategoryTab'

import AppSelect from '@/components/ui/AppSelect'
export default function StaffListPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState('directory') // 'directory', 'assignments', 'depts', 'categories'

  // Filter states
  const [search, setSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [deptFilter, setDeptFilter] = useState('')
  const [desigFilter, setDesigFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [teachingFilter, setTeachingFilter] = useState('')
  const [page, setPage] = useState(1)

  // Metadata queries
  const { data: categories = [] } = useQuery({
    queryKey: ['staff-categories'],
    queryFn: () => staffApi.getCategories(),
  })

  const { data: departments = [] } = useQuery({
    queryKey: ['staff-departments'],
    queryFn: () => staffApi.getDepartments(),
  })

  const { data: designations = [] } = useQuery({
    queryKey: ['staff-designations', deptFilter],
    queryFn: () => staffApi.getDesignations({ department: deptFilter || undefined }),
  })

  // Staff query
  const { data: staffData, isLoading } = useQuery({
    queryKey: [
      'staff-list',
      search,
      categoryFilter,
      deptFilter,
      desigFilter,
      typeFilter,
      statusFilter,
      teachingFilter,
      page,
    ],
    queryFn: () =>
      staffApi.getStaffMembers({
        search: search || undefined,
        category: categoryFilter || undefined,
        department: deptFilter || undefined,
        designation: desigFilter || undefined,
        employment_type: typeFilter || undefined,
        employment_status: statusFilter || undefined,
        is_teaching: teachingFilter || undefined,
        page,
      }),
  })

  const staffList = staffData?.results || (Array.isArray(staffData) ? staffData : [])
  const totalCount = staffData?.count ?? staffList.length
  const totalPages = Math.ceil(totalCount / 20) || 1

  const toggleStatusMutation = useMutation({
    mutationFn: ({ id, is_active }) => {
      if (is_active) return staffApi.activateStaffMember(id)
      return staffApi.deactivateStaffMember(id)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['staff-list'])
    },
  })

  const getLoginStatusBadge = (staff) => {
    if (staff.has_account) {
      return <Badge variant="success">Account Active</Badge>
    }
    switch (staff.invitation_status) {
      case 'PENDING':
        return <Badge variant="warning">Invite Pending</Badge>
      case 'EXPIRED':
        return <Badge variant="danger">Invite Expired</Badge>
      case 'REVOKED':
        return <Badge variant="neutral">Invite Revoked</Badge>
      default:
        return <Badge variant="neutral">No Account</Badge>
    }
  }

  const getEmploymentStatusBadge = (status) => {
    switch (status) {
      case 'ACTIVE':
        return <Badge variant="success">Active</Badge>
      case 'ON_LEAVE':
        return <Badge variant="warning">On Leave</Badge>
      case 'RESIGNED':
        return <Badge variant="neutral">Resigned</Badge>
      case 'TERMINATED':
        return <Badge variant="danger">Terminated</Badge>
      default:
        return <Badge variant="neutral">{status}</Badge>
    }
  }

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Staff Management</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Manage teaching and non-teaching personnel, employee IDs, logins, and academic assignments.
          </p>
        </div>
        {activeTab === 'directory' && (
          <Button onClick={() => navigate('/staff/new')}>
            + Onboard Staff Member
          </Button>
        )}
      </div>

      {/* Main Tabs Navigation */}
      <div className="border-b border-border">
        <nav className="flex space-x-6 overflow-x-auto" aria-label="Tabs">
          <button
            onClick={() => setActiveTab('directory')}
            className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer whitespace-nowrap ${
              activeTab === 'directory'
                ? 'border-primary text-primary font-semibold'
                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
            }`}
          >
            1. Staff Directory
          </button>
          <button
            onClick={() => setActiveTab('assignments')}
            className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer whitespace-nowrap ${
              activeTab === 'assignments'
                ? 'border-primary text-primary font-semibold'
                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
            }`}
          >
            2. Teacher Assignments
          </button>
          <button
            onClick={() => setActiveTab('depts')}
            className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer whitespace-nowrap ${
              activeTab === 'depts'
                ? 'border-primary text-primary font-semibold'
                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
            }`}
          >
            3. Departments & Designations
          </button>
          <button
            onClick={() => setActiveTab('categories')}
            className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer whitespace-nowrap ${
              activeTab === 'categories'
                ? 'border-primary text-primary font-semibold'
                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
            }`}
          >
            4. Staff Categories
          </button>
        </nav>
      </div>

      {/* Tab Panels */}
      {activeTab === 'assignments' && (
        <div className="bg-background p-6 rounded-xl border border-border shadow-xs">
          <TeacherAssignmentTab />
        </div>
      )}

      {activeTab === 'depts' && (
        <div className="bg-background p-6 rounded-xl border border-border shadow-xs">
          <DepartmentDesignationTab />
        </div>
      )}

      {activeTab === 'categories' && (
        <div className="bg-background p-6 rounded-xl border border-border shadow-xs">
          <StaffCategoryTab />
        </div>
      )}

      {activeTab === 'directory' && (
        <div className="space-y-4">
          {/* Filters Bar */}
          <div className="bg-background p-4 rounded-xl border border-border shadow-xs space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              {/* Search */}
              <div className="md:col-span-2 relative">
                <input
                  type="text"
                  placeholder="Search by name, employee ID, mobile, or email..."
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value)
                    setPage(1)
                  }}
                  className="w-full pl-9 pr-4 py-2 text-sm rounded-lg border border-border focus:outline-hidden focus:ring-2 focus:ring-ring focus:border-transparent"
                />
                <svg
                  className="w-4 h-4 text-muted-foreground absolute left-3 top-3"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
              </div>

              {/* Category */}
              <div>
                <AppSelect
                  value={categoryFilter}
                  onChange={(e) => {
                    setCategoryFilter(e.target.value)
                    setPage(1)
                  }}
                  className="w-full text-xs rounded-lg border border-border bg-background py-2 px-3 text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring"
                >
                  <option value="">All Categories</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} {c.is_teaching ? '(Teaching)' : ''}
                    </option>
                  ))}
                </AppSelect>
              </div>

              {/* Department */}
              <div>
                <AppSelect
                  value={deptFilter}
                  onChange={(e) => {
                    setDeptFilter(e.target.value)
                    setDesigFilter('')
                    setPage(1)
                  }}
                  className="w-full text-xs rounded-lg border border-border bg-background py-2 px-3 text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring"
                >
                  <option value="">All Departments</option>
                  {departments.map((d) => (
                    <option key={d.id} value={d.id}>{d.name}</option>
                  ))}
                </AppSelect>
              </div>
            </div>

            {/* Row 2 filters */}
            <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-5 gap-3 pt-2 border-t border-border text-xs">
              <div>
                <AppSelect
                  value={desigFilter}
                  onChange={(e) => {
                    setDesigFilter(e.target.value)
                    setPage(1)
                  }}
                  className="w-full rounded-md border border-border bg-background py-1.5 px-2 text-foreground"
                >
                  <option value="">All Designations</option>
                  {designations.map((d) => (
                    <option key={d.id} value={d.id}>{d.name}</option>
                  ))}
                </AppSelect>
              </div>

              <div>
                <AppSelect
                  value={typeFilter}
                  onChange={(e) => {
                    setTypeFilter(e.target.value)
                    setPage(1)
                  }}
                  className="w-full rounded-md border border-border bg-background py-1.5 px-2 text-foreground"
                >
                  <option value="">All Employment Types</option>
                  <option value="PERMANENT">Permanent</option>
                  <option value="CONTRACT">Contract</option>
                  <option value="PART_TIME">Part-time</option>
                  <option value="TEMPORARY">Temporary</option>
                </AppSelect>
              </div>

              <div>
                <AppSelect
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value)
                    setPage(1)
                  }}
                  className="w-full rounded-md border border-border bg-background py-1.5 px-2 text-foreground"
                >
                  <option value="">All Statuses</option>
                  <option value="ACTIVE">Active</option>
                  <option value="ON_LEAVE">On Leave</option>
                  <option value="RESIGNED">Resigned</option>
                  <option value="TERMINATED">Terminated</option>
                </AppSelect>
              </div>

              <div>
                <AppSelect
                  value={teachingFilter}
                  onChange={(e) => {
                    setTeachingFilter(e.target.value)
                    setPage(1)
                  }}
                  className="w-full rounded-md border border-border bg-background py-1.5 px-2 text-foreground"
                >
                  <option value="">All Roles</option>
                  <option value="true">Teaching Staff Only</option>
                  <option value="false">Non-Teaching Only</option>
                </AppSelect>
              </div>

              <div className="flex items-center justify-end">
                {(search || categoryFilter || deptFilter || desigFilter || typeFilter || statusFilter || teachingFilter) && (
                  <button
                    onClick={() => {
                      setSearch('')
                      setCategoryFilter('')
                      setDeptFilter('')
                      setDesigFilter('')
                      setTypeFilter('')
                      setStatusFilter('')
                      setTeachingFilter('')
                      setPage(1)
                    }}
                    className="text-xs text-primary hover:text-primary font-semibold cursor-pointer"
                  >
                    Clear Filters
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Directory Table */}
          <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-foreground">
                <thead className="bg-muted/50 border-b border-border text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                  <tr>
                    <th className="px-5 py-3">Employee</th>
                    <th className="px-5 py-3">Category & Role</th>
                    <th className="px-5 py-3">Department & Designation</th>
                    <th className="px-5 py-3">Employment</th>
                    <th className="px-5 py-3">Portal Login</th>
                    <th className="px-5 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {isLoading ? (
                    <tr>
                      <td colSpan={6} className="text-center py-12 text-muted-foreground">
                        Loading staff records...
                      </td>
                    </tr>
                  ) : staffList.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="text-center py-12 text-muted-foreground">
                        No staff members found matching the selected filters.
                      </td>
                    </tr>
                  ) : (
                    staffList.map((staff) => (
                      <tr key={staff.id} className="hover:bg-muted/50 transition-colors">
                        <td className="px-5 py-3.5">
                          <div className="flex items-center gap-3">
                            {staff.photo_url ? (
                              <img
                                src={staff.photo_url}
                                alt={staff.full_name}
                                className="w-10 h-10 rounded-full object-cover border border-border"
                              />
                            ) : (
                              <div className="w-10 h-10 rounded-full bg-primary/15 text-primary flex items-center justify-center font-bold text-sm border border-primary/30 shrink-0">
                                {staff.full_name?.charAt(0) || 'S'}
                              </div>
                            )}
                            <div>
                              <Link
                                to={`/staff/${staff.id}`}
                                className="font-semibold text-foreground hover:text-primary transition"
                              >
                                {staff.full_name}
                              </Link>
                              <div className="flex items-center gap-2 mt-0.5">
                                <span className="font-mono text-xs px-1.5 py-0.2 bg-muted border border-border rounded text-foreground">
                                  {staff.employee_id}
                                </span>
                                {staff.mobile_number && (
                                  <span className="text-xs text-muted-foreground">{staff.mobile_number}</span>
                                )}
                              </div>
                            </div>
                          </div>
                        </td>

                        <td className="px-5 py-3.5">
                          <div className="space-y-1">
                            <span className="text-xs font-semibold text-foreground">{staff.category_name}</span>
                            <div>
                              {staff.is_teaching ? (
                                <Badge variant="primary">Teaching</Badge>
                              ) : (
                                <Badge variant="neutral">Non-Teaching</Badge>
                              )}
                            </div>
                          </div>
                        </td>

                        <td className="px-5 py-3.5">
                          <div className="text-xs">
                            <p className="font-semibold text-foreground">{staff.designation_name || '—'}</p>
                            <p className="text-muted-foreground mt-0.5">{staff.department_name || 'Institution-wide'}</p>
                          </div>
                        </td>

                        <td className="px-5 py-3.5">
                          <div className="space-y-1">
                            {getEmploymentStatusBadge(staff.employment_status)}
                            <div className="text-[11px] text-muted-foreground">
                              {staff.employment_type_display || staff.employment_type}
                            </div>
                          </div>
                        </td>

                        <td className="px-5 py-3.5">
                          {getLoginStatusBadge(staff)}
                        </td>

                        <td className="px-5 py-3.5 text-right space-x-2 whitespace-nowrap">
                          <Link
                            to={`/staff/${staff.id}`}
                            className="text-xs font-semibold text-primary hover:text-primary"
                          >
                            Dossier
                          </Link>
                          <Link
                            to={`/staff/${staff.id}/edit`}
                            className="text-xs font-semibold text-muted-foreground hover:text-foreground"
                          >
                            Edit
                          </Link>
                          <button
                            onClick={() =>
                              toggleStatusMutation.mutate({
                                id: staff.id,
                                is_active: !staff.is_active,
                              })
                            }
                            className={`text-xs font-semibold cursor-pointer ${
                              staff.is_active
                                ? 'text-amber-600 hover:text-amber-800'
                                : 'text-primary hover:text-primary'
                            }`}
                          >
                            {staff.is_active ? 'Deactivate' : 'Activate'}
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            <AppPagination
              page={page}
              totalPages={totalPages}
              totalCount={totalCount}
              onPageChange={setPage}
            />
          </div>
        </div>
      )}
    </div>
  )
}

