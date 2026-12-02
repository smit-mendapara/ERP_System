import React, { useState } from 'react'
import AppPagination from '@/components/ui/AppPagination'
import AppSelect from '@/components/ui/AppSelect'

export default function CatalogueTab({
  books = [],
  categories = [],
  authors = [],
  publishers = [],
  onAddBook,
  onEditBook,
  onArchiveBook,
  onViewCopies,
  search,
  setSearch,
  categoryFilter,
  setCategoryFilter,
  availableOnly,
  setAvailableOnly,
  bookPage = 1,
  totalBookPages = 1,
  totalBooksCount,
  onBookPageChange,
}) {
  const [selectedBook, setSelectedBook] = useState(null)

  return (
    <div className="space-y-6">
      {/* Top Filter Bar */}
      <div className="bg-background p-4 rounded-xl border border-border shadow-xs flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex-1 flex flex-wrap gap-3 items-center w-full">
          <div className="relative min-w-[240px] flex-1">
            <input
              type="text"
              placeholder="Search by title, ISBN, author, subject..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-muted/50 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring focus:bg-background transition"
            />
            <svg className="w-4 h-4 text-muted-foreground absolute left-3 top-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>

          <AppSelect
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-3 py-2 bg-muted/50 border border-border rounded-xl text-sm text-foreground focus:outline-hidden focus:ring-2 focus:ring-ring"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </AppSelect>

          <label className="flex items-center space-x-2 text-sm text-muted-foreground cursor-pointer select-none">
            <input
              type="checkbox"
              checked={availableOnly}
              onChange={(e) => setAvailableOnly(e.target.checked)}
              className="rounded-sm text-primary focus:ring-ring h-4 w-4"
            />
            <span>Available Copies Only</span>
          </label>
        </div>

        <button
          onClick={onAddBook}
          className="px-4 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-sm font-semibold shadow-xs flex items-center space-x-1 transition shrink-0"
        >
          <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          <span>Add New Title</span>
        </button>
      </div>

      {/* Catalogue Cards / Table */}
      {books.length === 0 ? (
        <div className="bg-background border border-border rounded-xl p-12 text-center text-muted-foreground">
          <p className="text-base font-semibold">No books match the search filters.</p>
          <p className="text-xs text-muted-foreground mt-1">Try clearing filters or add a new title to the catalogue.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {books.map((book) => {
            const authorNames = book.authors?.map((a) => a.name).join(', ') || 'Unknown Author'
            const isAvailable = book.available_copies_count > 0

            return (
              <div
                key={book.id}
                className="bg-background border border-border rounded-xl p-5 shadow-xs hover:border-border transition flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-start space-x-4">
                    {book.cover_image ? (
                      <img
                        src={book.cover_image}
                        alt={book.title}
                        className="w-16 h-22 object-cover rounded-lg border border-border shadow-2xs shrink-0"
                      />
                    ) : (
                      <div className="w-16 h-22 bg-primary/10 border border-primary/30 rounded-lg flex items-center justify-center text-indigo-400 font-bold text-xs shrink-0 text-center p-1">
                        No Cover
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-2">
                        {book.category && (
                          <span className="text-3xs font-bold uppercase tracking-wider px-2 py-0.5 bg-muted text-muted-foreground rounded-md truncate">
                            {book.category.name}
                          </span>
                        )}
                        {book.isbn && (
                          <span className="text-3xs font-mono text-muted-foreground">
                            ISBN: {book.isbn}
                          </span>
                        )}
                      </div>
                      <h4 className="text-base font-bold text-foreground mt-1 line-clamp-1">{book.title}</h4>
                      <p className="text-xs text-muted-foreground mt-0.5 truncate">{authorNames}</p>
                      {book.publisher && (
                        <p className="text-2xs text-muted-foreground mt-0.5">{book.publisher.name} {book.edition && `• ${book.edition}`}</p>
                      )}
                    </div>
                  </div>

                  {book.description && (
                    <p className="text-xs text-muted-foreground mt-3 line-clamp-2 leading-relaxed">
                      {book.description}
                    </p>
                  )}
                </div>

                <div className="mt-4 pt-3 border-t border-border">
                  <div className="flex items-center justify-between text-xs mb-3">
                    <span className="text-muted-foreground font-medium">Availability:</span>
                    <span className={`font-bold px-2 py-0.5 rounded-full ${
                      isAvailable ? 'bg-primary/10 text-primary' : 'bg-rose-50 text-rose-700'
                    }`}>
                      {book.available_copies_count} of {book.total_copies_count} available
                    </span>
                  </div>

                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => onViewCopies(book)}
                      className="flex-1 py-1.5 px-3 bg-muted hover:bg-muted text-foreground rounded-xl text-xs font-semibold transition"
                    >
                      Copies ({book.total_copies_count})
                    </button>
                    <button
                      onClick={() => onEditBook(book)}
                      className="py-1.5 px-3 bg-muted/50 hover:bg-primary/10 hover:text-primary text-muted-foreground border border-border rounded-xl text-xs font-semibold transition"
                    >
                      Edit
                    </button>
                    <button
                      onClick={() => onArchiveBook(book)}
                      className="py-1.5 px-3 bg-muted/50 hover:bg-rose-50 hover:text-rose-600 text-muted-foreground border border-border rounded-xl text-xs font-semibold transition"
                      title="Archive book"
                    >
                      Archive
                    </button>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {onBookPageChange && (
        <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs">
          <AppPagination
            page={bookPage}
            totalPages={totalBookPages}
            totalCount={totalBooksCount}
            onPageChange={onBookPageChange}
          />
        </div>
      )}
    </div>
  )
}
