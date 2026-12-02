import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import { noticesApi } from '../api/noticesApi'
import NoticeFormModal from '../components/NoticeFormModal'
import NoticeDetailModal from '../components/NoticeDetailModal'
import DeleteNoticeModal from '../components/DeleteNoticeModal'
import PortalNoticesPage from './PortalNoticesPage'

export default function NoticeManagementPage() {
  const { user } = useAuth()
  const queryClient = useQueryClient()

  const [activeSection, setActiveSection] = useState('SCHOOL_NOTICES') // 'SCHOOL_NOTICES' | 'MANAGE_NOTICES'
  const [activeTab, setActiveTab] = useState('ALL') // ALL, PUBLISHED, SCHEDULED, DRAFT, EXPIRED
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  // Modals state
  const [formModalOpen, setFormModalOpen] = useState(false)
  const [selectedNoticeForEdit, setSelectedNoticeForEdit] = useState(null)
  const [selectedNoticeForView, setSelectedNoticeForView] = useState(null)
  const [selectedNoticeForDelete, setSelectedNoticeForDelete] = useState(null)

  const roles = user?.roles || []
  const isSchoolAdmin = roles.some((r) => ['School Admin', 'Admin'].includes(r)) || user?.is_superuser
  const isPrincipal = roles.includes('Principal')
  const isTeacher = !isSchoolAdmin && !isPrincipal && roles.includes('Teacher')

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['notices-management', activeTab, search, page],
    queryFn: () =>
      noticesApi.getNotices({
        status: activeTab === 'ALL' ? undefined : activeTab,
        search: search || undefined,
        page,
      }),
  })

  const noticesList = data?.results || (Array.isArray(data) ? data : [])
  const totalCount = data?.count || noticesList.length

  const handleOpenCreate = () => {
    setSelectedNoticeForEdit(null)
    setFormModalOpen(true)
  }

  const handleOpenEdit = async (notice) => {
    try {
      // Fetch full detail with attachments
      const fullNotice = await noticesApi.getNotice(notice.id)
      setSelectedNoticeForEdit(fullNotice)
      setFormModalOpen(true)
    } catch (err) {
      console.error(err)
      setSelectedNoticeForEdit(notice)
      setFormModalOpen(true)
    }
  }

  const handleOpenView = async (notice) => {
    try {
      const fullNotice = await noticesApi.getNotice(notice.id)
      setSelectedNoticeForView(fullNotice)
    } catch (err) {
      console.error(err)
      setSelectedNoticeForView(notice)
    }
  }

  const handleDeleteConfirm = async (noticeId) => {
    await noticesApi.deleteNotice(noticeId)
    refetch()
    queryClient.invalidateQueries({ queryKey: ['notices-management'] })
  }

  const tabs = [
    { id: 'ALL', label: 'All Notices' },
    { id: 'PUBLISHED', label: 'Published' },
    { id: 'SCHEDULED', label: 'Scheduled' },
    { id: 'DRAFT', label: 'Drafts' },
    { id: 'EXPIRED', label: 'Expired' },
  ]

  const getStatusBadge = (status) => {
    switch (status) {
      case 'PUBLISHED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-primary/10 text-primary border border-primary/30">Published</span>
      case 'SCHEDULED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">Scheduled</span>
      case 'DRAFT':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-muted text-foreground border border-border">Draft</span>
      case 'EXPIRED':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">Expired</span>
      default:
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-muted text-foreground">{status}</span>
    }
  }

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">Notice Board</h1>
            {isTeacher && (
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-primary/10 text-primary border border-primary/30">
                Teacher View
              </span>
            )}
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Browse official school announcements or publish notices for your classes.
          </p>
        </div>

        {activeSection === 'MANAGE_NOTICES' && (
          <button
            type="button"
            onClick={handleOpenCreate}
            className="inline-flex items-center px-4 py-2.5 rounded-xl bg-primary hover:bg-primary/90 text-white text-sm font-semibold shadow-xs transition"
          >
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            Create Notice
          </button>
        )}
      </div>

      {/* Top Level Sections */}
      <div className="flex border-b border-border space-x-6">
        <button
          type="button"
          onClick={() => setActiveSection('SCHOOL_NOTICES')}
          className={`pb-3 text-sm font-semibold border-b-2 transition cursor-pointer flex items-center gap-2 ${
            activeSection === 'SCHOOL_NOTICES'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          <span>📢</span>
          <span>1. School Notices</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveSection('MANAGE_NOTICES')}
          className={`pb-3 text-sm font-semibold border-b-2 transition cursor-pointer flex items-center gap-2 ${
            activeSection === 'MANAGE_NOTICES'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          <span>✍️</span>
          <span>{isTeacher ? '2. Publish Notice for Class' : '2. Manage & Publish Notices'}</span>
        </button>
      </div>

      {activeSection === 'SCHOOL_NOTICES' ? (
        <PortalNoticesPage isEmbedded={true} />
      ) : (
        <div className="space-y-6">
          {/* Filter Tabs & Search */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-border pb-3">
            <div className="flex space-x-2 overflow-x-auto">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => {
                    setActiveTab(tab.id)
                    setPage(1)
                  }}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
                    activeTab === tab.id
                      ? 'bg-primary text-white shadow-xs'
                      : 'text-muted-foreground hover:text-foreground hover:bg-muted'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

        <div className="relative sm:w-72">
          <input
            type="text"
            placeholder="Search notices by title or content..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="w-full pl-9 pr-3 py-1.5 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition"
          />
          <svg className="w-4 h-4 text-muted-foreground absolute left-3 top-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>
      </div>

      {/* Notices Table */}
      <div className="bg-background rounded-2xl border border-border shadow-2xs overflow-hidden">
        {isLoading ? (
          <div className="p-12 text-center text-xs text-muted-foreground">Loading notices...</div>
        ) : noticesList.length === 0 ? (
          <div className="p-12 text-center space-y-2">
            <div className="w-12 h-12 rounded-full bg-muted text-muted-foreground flex items-center justify-center mx-auto text-xl">
              📢
            </div>
            <p className="text-sm font-semibold text-foreground">No notices found</p>
            <p className="text-xs text-muted-foreground">
              {search ? 'Try adjusting your search criteria.' : 'Create your first announcement to get started.'}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs text-left">
              <thead className="bg-muted/50 font-semibold text-foreground uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="px-5 py-3.5">Notice & Content Preview</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-4 py-3.5">Target Audience</th>
                  <th className="px-4 py-3.5">Author</th>
                  <th className="px-4 py-3.5">Publication Date</th>
                  <th className="px-4 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {noticesList.map((notice) => {
                  const effective = notice.effective_status || notice.status
                  return (
                    <tr key={notice.id} className="hover:bg-muted/50 transition">
                      <td className="px-5 py-4 max-w-md">
                        <div className="flex items-center space-x-2">
                          <button
                            type="button"
                            onClick={() => handleOpenView(notice)}
                            className="font-bold text-foreground hover:text-primary transition text-sm truncate text-left"
                          >
                            {notice.title}
                          </button>
                          {notice.is_edited && (
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-primary/10 text-primary border border-primary/30 shrink-0">
                              Edited
                            </span>
                          )}
                          {notice.attachment_count > 0 && (
                            <span className="flex items-center text-[11px] text-muted-foreground shrink-0" title={`${notice.attachment_count} attachment(s)`}>
                              📎 {notice.attachment_count}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                          {notice.body_preview}
                        </p>
                      </td>

                      <td className="px-4 py-4 whitespace-nowrap">
                        {getStatusBadge(effective)}
                      </td>

                      <td className="px-4 py-4">
                        <div className="flex flex-wrap gap-1">
                          {notice.target_roles?.map((r) => (
                            <span key={r} className="px-2 py-0.5 rounded bg-muted font-medium text-[11px] text-foreground">
                              {r}
                            </span>
                          ))}
                        </div>
                        {notice.target_classes_detail && notice.target_classes_detail.length > 0 && (
                          <div className="text-[11px] text-primary font-medium mt-1 truncate max-w-xs">
                            {notice.target_classes_detail.map((c) => c.class_name).join(', ')}
                          </div>
                        )}
                      </td>

                      <td className="px-4 py-4 whitespace-nowrap text-muted-foreground">
                        {notice.author_name || 'System'}
                      </td>

                      <td className="px-4 py-4 whitespace-nowrap text-muted-foreground">
                        <div>
                          {new Date(notice.publish_at).toLocaleDateString(undefined, {
                            month: 'short',
                            day: 'numeric',
                            year: 'numeric',
                          })}
                        </div>
                        <div className="text-[11px] text-muted-foreground">
                          {notice.expire_at
                            ? `Expires: ${new Date(notice.expire_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}`
                            : 'No expiry'}
                        </div>
                      </td>

                      <td className="px-4 py-4 text-right whitespace-nowrap">
                        <div className="flex items-center justify-end space-x-2">
                          <button
                            type="button"
                            onClick={() => handleOpenView(notice)}
                            className="px-2.5 py-1 text-xs font-semibold text-foreground bg-muted hover:bg-muted rounded-lg transition"
                          >
                            View
                          </button>
                          <button
                            type="button"
                            onClick={() => handleOpenEdit(notice)}
                            className="px-2.5 py-1 text-xs font-semibold text-primary bg-primary/10 hover:bg-primary/15 rounded-lg transition"
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            onClick={() => setSelectedNoticeForDelete(notice)}
                            className="px-2.5 py-1 text-xs font-semibold text-destructive bg-destructive/10 hover:bg-red-100 rounded-lg transition"
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )}

      {/* Modals */}
      <NoticeFormModal
        isOpen={formModalOpen}
        notice={selectedNoticeForEdit}
        isTeacher={isTeacher}
        onClose={() => setFormModalOpen(false)}
        onSuccess={() => {
          refetch()
          queryClient.invalidateQueries({ queryKey: ['notices-management'] })
        }}
      />

      <NoticeDetailModal
        isOpen={Boolean(selectedNoticeForView)}
        notice={selectedNoticeForView}
        onClose={() => setSelectedNoticeForView(null)}
      />

      <DeleteNoticeModal
        isOpen={Boolean(selectedNoticeForDelete)}
        notice={selectedNoticeForDelete}
        onClose={() => setSelectedNoticeForDelete(null)}
        onConfirm={handleDeleteConfirm}
      />
    </div>
  )
}
