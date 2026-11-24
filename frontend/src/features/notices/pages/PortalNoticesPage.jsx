import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { noticesApi } from '../api/noticesApi'
import NoticeDetailModal from '../components/NoticeDetailModal'

export default function PortalNoticesPage({ isAlumniNews = false }) {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [selectedNotice, setSelectedNotice] = useState(null)
  const navigate = useNavigate()

  const { data, isLoading } = useQuery({
    queryKey: ['portal-notices', search, page],
    queryFn: () =>
      noticesApi.getPortalNotices({
        search: search || undefined,
        page,
      }),
  })

  const notices = data?.results || (Array.isArray(data) ? data : [])
  const totalCount = data?.count || notices.length

  const handleOpenNotice = async (notice) => {
    try {
      const full = await noticesApi.getPortalNotice(notice.id)
      setSelectedNotice(full)
    } catch (err) {
      console.error(err)
      setSelectedNotice(notice)
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            {isAlumniNews ? 'School News & Announcements' : 'Notice Board'}
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            {isAlumniNews
              ? 'Stay connected with official school newsletters, institutional milestones, and campus updates.'
              : 'Official school broadcasts, academic circulars, and departmental announcements.'}
          </p>
        </div>

        {/* Search */}
        <div className="relative sm:w-72">
          <input
            type="text"
            placeholder="Search announcements..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="w-full pl-9 pr-3 py-2 text-xs border border-slate-200 rounded-xl focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 outline-none transition bg-white"
          />
          <svg className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>
      </div>

      {/* Feed Listing */}
      {isLoading ? (
        <div className="p-12 text-center text-xs text-slate-400">Loading notices...</div>
      ) : notices.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center space-y-3 shadow-2xs">
          <div className="w-14 h-14 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto text-2xl">
            📢
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-slate-900">No Announcements</h3>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              {search
                ? 'No notices match your search term. Try adjusting your query.'
                : 'There are currently no active announcements published for you.'}
            </p>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {notices.map((notice) => (
            <div
              key={notice.id}
              onClick={() => handleOpenNotice(notice)}
              className="group bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs hover:border-indigo-300 hover:shadow-xs transition cursor-pointer"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="space-y-1.5 flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xs font-semibold text-slate-500">
                      {new Date(notice.publish_at).toLocaleDateString(undefined, {
                        month: 'short',
                        day: 'numeric',
                        year: 'numeric',
                      })}
                    </span>
                    {notice.is_edited && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-50 text-indigo-700 border border-indigo-200">
                        Edited
                      </span>
                    )}
                    {notice.attachment_count > 0 && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-slate-100 text-slate-600 flex items-center gap-1">
                        📎 {notice.attachment_count} {notice.attachment_count === 1 ? 'file' : 'files'}
                      </span>
                    )}
                  </div>

                  <h3 className="text-base font-bold text-slate-900 group-hover:text-indigo-600 transition leading-snug">
                    {notice.title}
                  </h3>

                  <p className="text-xs text-slate-600 line-clamp-2 leading-relaxed">
                    {notice.body_preview}
                  </p>
                </div>

                <div className="shrink-0 p-2 rounded-xl bg-slate-50 group-hover:bg-indigo-50 text-slate-400 group-hover:text-indigo-600 transition">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Notice Detail Modal */}
      <NoticeDetailModal
        isOpen={Boolean(selectedNotice)}
        notice={selectedNotice}
        onClose={() => setSelectedNotice(null)}
      />
    </div>
  )
}
