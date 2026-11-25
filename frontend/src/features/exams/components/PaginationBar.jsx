export default function PaginationBar({ page, totalPages, count, hasPrev, hasNext, onPageChange }) {
  if (!count || count <= 0) return null
  return (
    <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100 bg-slate-50/50 text-xs text-slate-600">
      <span>
        Page {page} of {Math.max(1, totalPages)} ({count} total)
      </span>
      <div className="flex items-center gap-2">
        <button
          type="button"
          disabled={!hasPrev}
          onClick={() => onPageChange(Math.max(1, page - 1))}
          className="px-3 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 font-medium"
        >
          ← Previous
        </button>
        <button
          type="button"
          disabled={!hasNext}
          onClick={() => onPageChange(page + 1)}
          className="px-3 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 font-medium"
        >
          Next →
        </button>
      </div>
    </div>
  )
}
