import React from 'react'
import { AppButton } from '@/components/ui/AppButton'
import { cn } from '@/lib/utils'

export function AppPagination({
  page = 1,
  totalPages = 1,
  totalCount,
  pageSize = 20,
  onPageChange,
  className = '',
}) {
  if (totalPages <= 1 && (totalCount === undefined || totalCount <= pageSize)) {
    return null
  }

  const start = totalCount !== undefined ? Math.min((page - 1) * pageSize + 1, totalCount) : null
  const end = totalCount !== undefined ? Math.min(page * pageSize, totalCount) : null

  return (
    <div
      className={cn(
        'px-5 py-3 border-t border-border bg-muted/50 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs',
        className
      )}
    >
      <span className="text-muted-foreground">
        {totalCount !== undefined ? (
          <>
            Showing <span className="font-semibold text-foreground">{start}</span>–
            <span className="font-semibold text-foreground">{end}</span> of{' '}
            <span className="font-semibold text-foreground">{totalCount}</span> results (Page{' '}
            <span className="font-semibold text-foreground">{page}</span> of{' '}
            <span className="font-semibold text-foreground">{totalPages}</span>)
          </>
        ) : (
          <>
            Page <span className="font-semibold text-foreground">{page}</span> of{' '}
            <span className="font-semibold text-foreground">{totalPages}</span>
          </>
        )}
      </span>
      <div className="flex items-center space-x-2">
        <AppButton
          variant="secondary"
          size="sm"
          disabled={page <= 1}
          onClick={() => onPageChange(Math.max(1, page - 1))}
          className="py-1 px-3 text-xs cursor-pointer"
        >
          Previous
        </AppButton>
        <AppButton
          variant="secondary"
          size="sm"
          disabled={page >= totalPages}
          onClick={() => onPageChange(Math.min(totalPages, page + 1))}
          className="py-1 px-3 text-xs cursor-pointer"
        >
          Next
        </AppButton>
      </div>
    </div>
  )
}

export default AppPagination
