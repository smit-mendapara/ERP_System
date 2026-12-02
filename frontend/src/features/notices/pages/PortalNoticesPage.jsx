import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { noticesApi } from '../api/noticesApi'
import NoticeDetailModal from '../components/NoticeDetailModal'

export default function PortalNoticesPage({ isAlumniNews = false, isEmbedded = false }) {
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
    <div className={isEmbedded ? "space-y-6" : "max-w-4xl mx-auto space-y-6"}>
      {/* Header */}
      {!isEmbedded && (
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-5">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              {isAlumniNews ? 'School News & Announcements' : 'Notice Board'}
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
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
              className="w-full pl-9 pr-3 py-2 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition bg-background"
            />
            <svg className="w-4 h-4 text-muted-foreground absolute left-3 top-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
        </div>
      )}

      {isEmbedded && (
        <div className="flex items-center justify-between gap-4">
          <div className="text-xs text-muted-foreground">
            Official announcements, institutional updates, and school-wide circulars published for you.
          </div>
          <div className="relative w-72">
            <input
              type="text"
              placeholder="Search announcements..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              className="w-full pl-9 pr-3 py-2 text-xs border border-border rounded-xl focus:ring-2 focus:ring-ring/20 focus:border-primary outline-none transition bg-background"
            />
            <svg className="w-4 h-4 text-muted-foreground absolute left-3 top-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
        </div>
      )}

      {/* Feed Listing */}
      {isLoading ? (
        <div className="p-12 text-center text-xs text-muted-foreground">Loading notices...</div>
      ) : notices.length === 0 ? (
        <div className="bg-background rounded-2xl border border-border p-12 text-center space-y-3 shadow-2xs">
          <div className="w-14 h-14 rounded-2xl bg-primary/10 text-primary flex items-center justify-center mx-auto text-2xl">
            📢
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-foreground">No Announcements</h3>
            <p className="text-xs text-muted-foreground max-w-sm mx-auto">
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
              className="group bg-background rounded-2xl border border-border p-5 shadow-2xs hover:border-primary/30 hover:shadow-xs transition cursor-pointer"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="space-y-1.5 flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xs font-semibold text-muted-foreground">
                      {new Date(notice.publish_at).toLocaleDateString(undefined, {
                        month: 'short',
                        day: 'numeric',
                        year: 'numeric',
                      })}
                    </span>
                    {notice.is_edited && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-primary/10 text-primary border border-primary/30">
                        Edited
                      </span>
                    )}
                    {notice.attachment_count > 0 && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-muted text-muted-foreground flex items-center gap-1">
                        📎 {notice.attachment_count} {notice.attachment_count === 1 ? 'file' : 'files'}
                      </span>
                    )}
                  </div>

                  <h3 className="text-base font-bold text-foreground group-hover:text-primary transition leading-snug">
                    {notice.title}
                  </h3>

                  <p className="text-xs text-muted-foreground line-clamp-2 leading-relaxed">
                    {notice.body_preview}
                  </p>
                </div>

                <div className="shrink-0 p-2 rounded-xl bg-muted/50 group-hover:bg-primary/10 text-muted-foreground group-hover:text-primary transition">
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
