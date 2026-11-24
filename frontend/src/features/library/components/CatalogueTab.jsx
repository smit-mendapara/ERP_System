import React, { useState } from 'react'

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
}) {
  const [selectedBook, setSelectedBook] = useState(null)

  return (
    <div className="space-y-6">
      {/* Top Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="flex-1 flex flex-wrap gap-3 items-center w-full">
          <div className="relative min-w-[240px] flex-1">
            <input
              type="text"
              placeholder="Search by title, ISBN, author, subject..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-indigo-500 focus:bg-white transition"
            />
            <svg className="w-4 h-4 text-slate-400 absolute left-3 top-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>

          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm text-slate-700 focus:outline-hidden focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>

          <label className="flex items-center space-x-2 text-sm text-slate-600 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={availableOnly}
              onChange={(e) => setAvailableOnly(e.target.checked)}
              className="rounded-sm text-indigo-600 focus:ring-indigo-500 h-4 w-4"
            />
            <span>Available Copies Only</span>
          </label>
        </div>

        <button
          onClick={onAddBook}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-xs flex items-center space-x-1 transition shrink-0"
        >
          <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          <span>Add New Title</span>
        </button>
      </div>

      {/* Catalogue Cards / Table */}
      {books.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-12 text-center text-slate-500">
          <p className="text-base font-semibold">No books match the search filters.</p>
          <p className="text-xs text-slate-400 mt-1">Try clearing filters or add a new title to the catalogue.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {books.map((book) => {
            const authorNames = book.authors?.map((a) => a.name).join(', ') || 'Unknown Author'
            const isAvailable = book.available_copies_count > 0

            return (
              <div
                key={book.id}
                className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs hover:border-slate-300 transition flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-start space-x-4">
                    {book.cover_image ? (
                      <img
                        src={book.cover_image}
                        alt={book.title}
                        className="w-16 h-22 object-cover rounded-lg border border-slate-200 shadow-2xs shrink-0"
                      />
                    ) : (
                      <div className="w-16 h-22 bg-indigo-50 border border-indigo-100 rounded-lg flex items-center justify-center text-indigo-400 font-bold text-xs shrink-0 text-center p-1">
                        No Cover
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-2">
                        {book.category && (
                          <span className="text-3xs font-bold uppercase tracking-wider px-2 py-0.5 bg-slate-100 text-slate-600 rounded-md truncate">
                            {book.category.name}
                          </span>
                        )}
                        {book.isbn && (
                          <span className="text-3xs font-mono text-slate-400">
                            ISBN: {book.isbn}
                          </span>
                        )}
                      </div>
                      <h4 className="text-base font-bold text-slate-900 mt-1 line-clamp-1">{book.title}</h4>
                      <p className="text-xs text-slate-500 mt-0.5 truncate">{authorNames}</p>
                      {book.publisher && (
                        <p className="text-2xs text-slate-400 mt-0.5">{book.publisher.name} {book.edition && `• ${book.edition}`}</p>
                      )}
                    </div>
                  </div>

                  {book.description && (
                    <p className="text-xs text-slate-600 mt-3 line-clamp-2 leading-relaxed">
                      {book.description}
                    </p>
                  )}
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100">
                  <div className="flex items-center justify-between text-xs mb-3">
                    <span className="text-slate-500 font-medium">Availability:</span>
                    <span className={`font-bold px-2 py-0.5 rounded-full ${
                      isAvailable ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
                    }`}>
                      {book.available_copies_count} of {book.total_copies_count} available
                    </span>
                  </div>

                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => onViewCopies(book)}
                      className="flex-1 py-1.5 px-3 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-xl text-xs font-semibold transition"
                    >
                      Copies ({book.total_copies_count})
                    </button>
                    <button
                      onClick={() => onEditBook(book)}
                      className="py-1.5 px-3 bg-slate-50 hover:bg-indigo-50 hover:text-indigo-600 text-slate-600 border border-slate-200 rounded-xl text-xs font-semibold transition"
                    >
                      Edit
                    </button>
                    <button
                      onClick={() => onArchiveBook(book)}
                      className="py-1.5 px-3 bg-slate-50 hover:bg-rose-50 hover:text-rose-600 text-slate-600 border border-slate-200 rounded-xl text-xs font-semibold transition"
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
    </div>
  )
}
