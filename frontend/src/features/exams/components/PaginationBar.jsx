export default function PaginationBar({ page, totalPages, count, hasPrev, hasNext, onPageChange }) {
  if (!count || count <= 0) return null
  return (
    <div className="flex items-center justify-between px-4 py-3 border-t border-border bg-muted/50 text-xs text-muted-foreground">
      <span>
        Page {page} of {Math.max(1, totalPages)} ({count} total)
      </span>
      <div className="flex items-center gap-2">
        <button
          type="button"
          disabled={!hasPrev}
          onClick={() => onPageChange(Math.max(1, page - 1))}
          className="px-3 py-1 rounded border border-border bg-background hover:bg-muted/50 disabled:opacity-40 font-medium"
        >
          ← Previous
        </button>
        <button
          type="button"
          disabled={!hasNext}
          onClick={() => onPageChange(page + 1)}
          className="px-3 py-1 rounded border border-border bg-background hover:bg-muted/50 disabled:opacity-40 font-medium"
        >
          Next →
        </button>
      </div>
    </div>
  )
}
