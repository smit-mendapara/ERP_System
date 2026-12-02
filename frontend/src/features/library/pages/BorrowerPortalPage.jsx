import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '@/features/auth/context/AuthContext'
import libraryApi from '../api/libraryApi'
import Badge from '@/components/ui/AppBadge'
import AppSelect from '@/components/ui/AppSelect'
import AppPagination from '@/components/ui/AppPagination'

export default function BorrowerPortalPage() {
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState('loans')
  const [bookSearch, setBookSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [cataloguePage, setCataloguePage] = useState(1)
  const [loansPage, setLoansPage] = useState(1)
  const [resPage, setResPage] = useState(1)
  const [finesPage, setFinesPage] = useState(1)
  const [historyPage, setHistoryPage] = useState(1)
  const [reserveModalBook, setReserveModalBook] = useState(null)
  const [reserveNotes, setReserveNotes] = useState('')
  const [actionMessage, setActionMessage] = useState(null)
  const [actionError, setActionError] = useState(null)

  // 1. Borrower Profile & Eligibility
  const {
    data: profile,
    isLoading: profileLoading,
    error: profileError,
  } = useQuery({
    queryKey: ['my-library-profile', user?.id],
    queryFn: libraryApi.getMyProfile,
    retry: 1,
  })

  // 2. Loans Query
  const { data: myLoans = [], isLoading: loansLoading } = useQuery({
    queryKey: ['my-library-loans', user?.id],
    queryFn: libraryApi.getMyLoans,
    enabled: Boolean(profile),
  })

  // 3. Reservations Query
  const { data: myReservations = [], isLoading: resLoading } = useQuery({
    queryKey: ['my-library-reservations', user?.id],
    queryFn: libraryApi.getMyReservations,
    enabled: Boolean(profile),
  })

  // 4. Fines Query
  const { data: myFines = [], isLoading: finesLoading } = useQuery({
    queryKey: ['my-library-fines', user?.id],
    queryFn: libraryApi.getMyFines,
    enabled: Boolean(profile),
  })

  // 5. Notifications Query
  const { data: myNotifications = [], isLoading: notifsLoading } = useQuery({
    queryKey: ['my-library-notifications', user?.id],
    queryFn: () => libraryApi.getMyNotifications(),
    enabled: Boolean(profile),
  })

  // 6. Catalogue Query (for searching and reserving)
  const { data: booksData, isLoading: booksLoading } = useQuery({
    queryKey: ['library-books-catalogue', bookSearch, categoryFilter, cataloguePage],
    queryFn: () =>
      libraryApi.getBooks({
        search: bookSearch,
        category: categoryFilter || undefined,
        status: 'ACTIVE',
        page: cataloguePage,
      }),
  })
  const books = booksData?.results || (Array.isArray(booksData) ? booksData : [])
  const totalBooksCount = booksData?.count ?? books.length
  const totalBookPages = Math.ceil(totalBooksCount / 20) || 1

  const { data: categories = [] } = useQuery({
    queryKey: ['library-categories'],
    queryFn: libraryApi.getCategories,
  })

  // Mutations
  const renewMutation = useMutation({
    mutationFn: (loanId) => libraryApi.selfRenewLoan(loanId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-library-loans'] })
      queryClient.invalidateQueries({ queryKey: ['my-library-profile'] })
      setActionMessage('Book loan renewed successfully!')
      setActionError(null)
    },
    onError: (err) => {
      setActionError(err.response?.data?.detail || 'Failed to renew book.')
      setActionMessage(null)
    },
  })

  const reserveMutation = useMutation({
    mutationFn: ({ bookId, notes }) => libraryApi.selfReserveBook(bookId, notes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-library-reservations'] })
      queryClient.invalidateQueries({ queryKey: ['my-library-profile'] })
      setReserveModalBook(null)
      setReserveNotes('')
      setActionMessage('Book reserved successfully! You will be notified when it becomes ready for pickup.')
      setActionError(null)
    },
    onError: (err) => {
      setActionError(err.response?.data?.detail || 'Failed to place reservation.')
      setActionMessage(null)
    },
  })

  const cancelReservationMutation = useMutation({
    mutationFn: (reservationId) => libraryApi.selfCancelReservation(reservationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-library-reservations'] })
      setActionMessage('Reservation cancelled successfully.')
      setActionError(null)
    },
    onError: (err) => {
      setActionError(err.response?.data?.detail || 'Failed to cancel reservation.')
      setActionMessage(null)
    },
  })

  const markReadMutation = useMutation({
    mutationFn: (notifId) => libraryApi.markNotificationRead(notifId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-library-notifications'] })
    },
  })

  // Normalized arrays
  const loansList = Array.isArray(myLoans) ? myLoans : (myLoans?.results || [])
  const reservationsList = Array.isArray(myReservations) ? myReservations : (myReservations?.results || [])
  const finesList = Array.isArray(myFines) ? myFines : (myFines?.results || [])
  const notifsList = Array.isArray(myNotifications) ? myNotifications : (myNotifications?.results || [])

  // Derived loan subsets
  const activeLoans = loansList.filter((l) => l.status === 'ACTIVE')
  const historyLoans = loansList.filter((l) => l.status === 'RETURNED' || l.status === 'LOST')

  // Pagination page sizes
  const PAGE_SIZE = 10
  const pagedActiveLoans = activeLoans.slice((loansPage - 1) * PAGE_SIZE, loansPage * PAGE_SIZE)
  const totalLoanPages = Math.ceil(activeLoans.length / PAGE_SIZE) || 1

  const pagedReservations = reservationsList.slice((resPage - 1) * PAGE_SIZE, resPage * PAGE_SIZE)
  const totalResPages = Math.ceil(reservationsList.length / PAGE_SIZE) || 1

  const pagedFines = finesList.slice((finesPage - 1) * PAGE_SIZE, finesPage * PAGE_SIZE)
  const totalFinePages = Math.ceil(finesList.length / PAGE_SIZE) || 1

  const pagedHistoryLoans = historyLoans.slice((historyPage - 1) * PAGE_SIZE, historyPage * PAGE_SIZE)
  const totalHistoryPages = Math.ceil(historyLoans.length / PAGE_SIZE) || 1

  // Calculated metrics
  const overdueLoans = activeLoans.filter((l) => {
    const today = new Date().toISOString().split('T')[0]
    return l.due_date < today
  })

  const readyReservations = reservationsList.filter((r) => r.status === 'READY_FOR_COLLECTION')

  const totalAssessedFines = finesList.reduce((sum, f) => sum + parseFloat(f.assessed_amount || 0), 0)
  const totalPaidFines = finesList.reduce((sum, f) => sum + parseFloat(f.paid_amount || 0), 0)
  const totalWaivedFines = finesList.reduce((sum, f) => sum + parseFloat(f.waived_amount || 0), 0)
  const outstandingFineBalance = finesList.reduce((sum, f) => sum + parseFloat(f.balance_amount || 0), 0)
  const unreadNotifsCount = notifsList.filter((n) => !n.is_read).length

  if (profileLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] text-muted-foreground">
        <div className="w-10 h-10 border-4 border-primary/30 border-t-indigo-600 rounded-full animate-spin"></div>
        <p className="mt-4 text-sm font-medium">Loading your library profile...</p>
      </div>
    )
  }

  if (profileError || !profile) {
    return (
      <div className="max-w-3xl mx-auto my-12 p-8 bg-background border border-border rounded-xl shadow-xs text-center space-y-4">
        <div className="w-16 h-16 bg-amber-50 text-amber-600 rounded-xl mx-auto flex items-center justify-center border border-amber-200">
          <svg className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <h2 className="text-xl font-bold text-foreground">Borrower Profile Not Linked</h2>
        <p className="text-sm text-muted-foreground max-w-lg mx-auto">
          No Student or Staff borrower profile is currently linked to your user account. Self-service
          borrowing, active loans, and fine tracking are enabled for users with active Student or Staff records.
        </p>
        <p className="text-xs text-muted-foreground">
          If you believe this is in error, please contact the school library administrator or registrar.
        </p>
        <div className="pt-4 flex items-center justify-center gap-3">
          <Link
            to="/"
            className="px-4 py-2 text-sm font-semibold text-white bg-primary rounded-lg hover:bg-primary/90 transition shadow-xs"
          >
            Return to Overview
          </Link>
          <button
            type="button"
            onClick={async () => {
              await logout()
              navigate('/login', { replace: true })
            }}
            className="px-4 py-2 text-sm font-semibold text-destructive border border-destructive/30 rounded-lg hover:bg-destructive/10 transition shadow-xs cursor-pointer"
          >
            Sign out
          </button>
        </div>
      </div>
    )
  }

  const { eligibility, settings } = profile

  return (
    <div className="space-y-6 pb-12">
      {/* Notifications Alert Banner if books ready for pickup */}
      {readyReservations.length > 0 && (
        <div className="bg-primary/10 border border-emerald-300 rounded-xl p-4 flex items-center justify-between shadow-xs">
          <div className="flex items-center space-x-3">
            <span className="flex h-3 w-3 relative">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500"></span>
            </span>
            <div>
              <p className="text-sm font-bold text-emerald-900">
                You have {readyReservations.length} book{readyReservations.length > 1 ? 's' : ''} ready for collection!
              </p>
              <p className="text-xs text-primary">
                Please collect your reserved copy at the library circulation desk before the pickup deadline.
              </p>
            </div>
          </div>
          <button
            onClick={() => setActiveTab('reservations')}
            className="px-3 py-1.5 bg-primary text-white font-medium text-xs rounded-xl hover:bg-emerald-700 transition"
          >
            View Details
          </button>
        </div>
      )}

      {/* Dismissible Feedback Banners */}
      {actionMessage && (
        <div className="bg-primary/10 border border-primary/30 text-primary px-4 py-3 rounded-xl text-sm flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <svg className="w-5 h-5 text-primary" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
            </svg>
            <span>{actionMessage}</span>
          </div>
          <button onClick={() => setActionMessage(null)} className="text-primary hover:text-primary text-sm font-semibold">✕</button>
        </div>
      )}

      {actionError && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 rounded-xl text-sm flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <svg className="w-5 h-5 text-rose-600" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
            </svg>
            <span>{actionError}</span>
          </div>
          <button onClick={() => setActionError(null)} className="text-rose-600 hover:text-rose-800 text-sm font-semibold">✕</button>
        </div>
      )}

      {/* Profile Header & Summary Cards */}
      <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
          <div className="flex items-center space-x-4">
            <div className="h-14 w-14 rounded-xl bg-primary text-white flex items-center justify-center font-bold text-xl shadow-xs">
              {profile.name.charAt(0).toUpperCase()}
            </div>
            <div>
              <div className="flex items-center space-x-2.5">
                <h1 className="text-2xl font-bold text-foreground">{profile.name}</h1>
                <Badge variant="primary">{profile.borrower_type.replace('_', ' ')}</Badge>
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                Identifier / ID: <span className="font-semibold text-foreground">{profile.identifier}</span>
                {eligibility && (
                  <span className="ml-3">
                    Borrowing Limit: <span className="font-semibold text-foreground">{eligibility.active_loans_count} / {eligibility.max_active_books} books</span>
                  </span>
                )}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {eligibility?.is_eligible ? (
              <span className="inline-flex items-center px-3 py-1 rounded-xl text-xs font-semibold bg-primary/10 text-primary border border-primary/30">
                ✓ Borrowing Active & Eligible
              </span>
            ) : (
              <span className="inline-flex items-center px-3 py-1 rounded-xl text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">
                ⚠ Borrowing Suspended / Limit Reached
              </span>
            )}
          </div>
        </div>

        {/* Quick Metric Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="p-4 bg-muted/50 border border-border rounded-xl">
            <p className="text-xs font-medium text-muted-foreground">Active Books Issued</p>
            <p className="text-2xl font-bold text-foreground mt-1">
              {activeLoans.length}
              <span className="text-xs font-normal text-muted-foreground ml-1">/ {eligibility?.max_active_books || '—'}</span>
            </p>
          </div>

          <div className={`p-4 border rounded-xl ${overdueLoans.length > 0 ? 'bg-rose-50 border-rose-200 text-rose-900' : 'bg-muted/50 border-border'}`}>
            <p className="text-xs font-medium text-muted-foreground">Overdue Books</p>
            <p className={`text-2xl font-bold mt-1 ${overdueLoans.length > 0 ? 'text-rose-600' : 'text-foreground'}`}>
              {overdueLoans.length}
            </p>
          </div>

          <div className="p-4 bg-muted/50 border border-border rounded-xl">
            <p className="text-xs font-medium text-muted-foreground">Active Reservations</p>
            <p className="text-2xl font-bold text-foreground mt-1">
              {myReservations.filter((r) => ['PENDING', 'READY_FOR_COLLECTION'].includes(r.status)).length}
            </p>
          </div>

          <div className={`p-4 border rounded-xl ${outstandingFineBalance > 0 ? 'bg-amber-50 border-amber-200' : 'bg-muted/50 border-border'}`}>
            <p className="text-xs font-medium text-muted-foreground">Outstanding Fines</p>
            <p className={`text-2xl font-bold mt-1 ${outstandingFineBalance > 0 ? 'text-amber-700' : 'text-foreground'}`}>
              ₹{outstandingFineBalance.toFixed(2)}
            </p>
          </div>
        </div>
      </div>

      {/* Main Tabs Navigation */}
      <div className="border-b border-border">
        <nav className="flex space-x-6 overflow-x-auto custom-scrollbar" aria-label="Tabs">
          {[
            { id: 'loans', label: `1. Borrowed Books (${activeLoans.length})` },
            { id: 'reservations', label: `2. Reservations (${myReservations.filter(r => ['PENDING', 'READY_FOR_COLLECTION'].includes(r.status)).length})` },
            { id: 'fines', label: `3. Fines & Ledger (${outstandingFineBalance > 0 ? '₹' + outstandingFineBalance.toFixed(2) : '0'})` },
            { id: 'history', label: `4. History (${historyLoans.length})` },
            { id: 'catalogue', label: '5. Search & Reserve' },
            { id: 'notifications', label: `6. Notifications ${unreadNotifsCount > 0 ? `(${unreadNotifsCount})` : ''}` },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-primary text-primary font-semibold'
                  : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab 1: My Borrowed Books */}
      {activeTab === 'loans' && (
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-foreground">Currently Borrowed Books</h2>
            <p className="text-xs text-muted-foreground">
              Self-renewals allowed: <span className="font-semibold">{settings?.allow_self_renew ? 'Yes' : 'No (Visit Desk)'}</span>
            </p>
          </div>

          {loansLoading ? (
            <div className="text-center py-12 text-muted-foreground">Loading your loans...</div>
          ) : activeLoans.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground space-y-2">
              <p className="text-sm font-semibold">You have no books currently checked out.</p>
              <p className="text-xs text-muted-foreground">Browse the catalogue below to reserve your next reading title.</p>
              <button
                onClick={() => setActiveTab('catalogue')}
                className="mt-3 px-4 py-2 bg-primary text-white text-xs font-semibold rounded-xl hover:bg-primary/90 transition"
              >
                Browse Books Catalogue
              </button>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead>
                  <tr className="bg-muted/50 text-muted-foreground text-xs font-semibold uppercase">
                    <th className="py-3 px-4">Book Details</th>
                    <th className="py-3 px-4">Accession / Barcode</th>
                    <th className="py-3 px-4">Issue Date</th>
                    <th className="py-3 px-4">Due Date</th>
                    <th className="py-3 px-4">Renewals</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {pagedActiveLoans.map((loan) => {
                    const isOverdue = new Date(loan.due_date) < new Date(new Date().toISOString().split('T')[0])
                    const canRenew = settings?.allow_self_renew && !isOverdue && loan.renewal_count < (loan.max_renewals_allowed || 2)

                    return (
                      <tr key={loan.id} className="hover:bg-muted/50 transition">
                        <td className="py-3.5 px-4">
                          <p className="font-semibold text-foreground">{loan.book_title || loan.book_copy?.book?.title || 'Untitled Book'}</p>
                          <p className="text-xs text-muted-foreground">{loan.book_isbn || loan.book_copy?.book?.isbn || '—'}</p>
                        </td>
                        <td className="py-3.5 px-4 font-mono text-xs">
                          {loan.accession_number || loan.book_copy?.accession_number || '—'}
                          <span className="block text-muted-foreground font-sans">{loan.barcode || loan.book_copy?.barcode || ''}</span>
                        </td>
                        <td className="py-3.5 px-4 text-muted-foreground text-xs">
                          {new Date(loan.issue_date).toLocaleDateString()}
                        </td>
                        <td className="py-3.5 px-4 text-xs">
                          <span className={isOverdue ? 'text-rose-600 font-bold' : 'text-foreground font-medium'}>
                            {new Date(loan.due_date).toLocaleDateString()}
                          </span>
                          {isOverdue && (
                            <span className="ml-2 inline-block px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-700">
                              OVERDUE
                            </span>
                          )}
                        </td>
                        <td className="py-3.5 px-4 text-xs text-muted-foreground">
                          {loan.renewal_count} / {loan.max_renewals_allowed || 2}
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          <button
                            disabled={!canRenew || renewMutation.isPending}
                            onClick={() => renewMutation.mutate(loan.id)}
                            className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition ${
                              canRenew
                                ? 'bg-primary/10 text-primary hover:bg-primary/15 border border-primary/30'
                                : 'bg-muted text-muted-foreground cursor-not-allowed'
                            }`}
                            title={
                              !settings?.allow_self_renew
                                ? 'Self-renewals are disabled by library policy'
                                : isOverdue
                                ? 'Overdue books must be returned to the counter'
                                : loan.renewal_count >= (loan.max_renewals_allowed || 2)
                                ? 'Maximum renewals reached'
                                : 'Renew loan'
                            }
                          >
                            {renewMutation.isPending ? 'Renewing...' : 'Renew Book'}
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}

          {activeLoans.length > PAGE_SIZE && (
            <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs mt-4">
              <AppPagination
                page={loansPage}
                totalPages={totalLoanPages}
                totalCount={activeLoans.length}
                onPageChange={setLoansPage}
              />
            </div>
          )}
        </div>
      )}

      {/* Tab 2: My Reservations */}
      {activeTab === 'reservations' && (
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-foreground">My Book Reservations</h2>
            <p className="text-xs text-muted-foreground">
              Hold duration for pickup: <span className="font-semibold">{settings?.reservation_hold_days || 3} days</span>
            </p>
          </div>

          {resLoading ? (
            <div className="text-center py-12 text-muted-foreground">Loading your reservations...</div>
          ) : reservationsList.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground space-y-2">
              <p className="text-sm font-semibold">You have no active or pending reservations.</p>
              <button
                onClick={() => setActiveTab('catalogue')}
                className="mt-3 px-4 py-2 bg-primary text-white text-xs font-semibold rounded-xl hover:bg-primary/90 transition"
              >
                Browse Catalogue to Reserve
              </button>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead>
                  <tr className="bg-muted/50 text-muted-foreground text-xs font-semibold uppercase">
                    <th className="py-3 px-4">Book Details</th>
                    <th className="py-3 px-4">Reserved Date</th>
                    <th className="py-3 px-4">Queue Position</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Pickup Deadline</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {pagedReservations.map((res) => {
                    const isReady = res.status === 'READY_FOR_COLLECTION'
                    const canCancel = ['PENDING', 'READY_FOR_COLLECTION'].includes(res.status)

                    return (
                      <tr key={res.id} className="hover:bg-muted/50 transition">
                        <td className="py-3.5 px-4 font-semibold text-foreground">
                          <p className="font-semibold text-foreground">{res.book_title || res.book?.title || 'Untitled Book'}</p>
                          <p className="text-xs text-muted-foreground font-mono">{res.book_isbn || res.book?.isbn || ''}</p>
                        </td>
                        <td className="py-3.5 px-4 text-xs text-muted-foreground">
                          {new Date(res.reserved_at).toLocaleDateString()}
                        </td>
                        <td className="py-3.5 px-4 text-xs font-bold text-primary">
                          {res.status === 'PENDING' ? `#${res.queue_position} in line` : '—'}
                        </td>
                        <td className="py-3.5 px-4 text-xs">
                          {isReady ? (
                            <Badge variant="success">READY FOR PICKUP</Badge>
                          ) : res.status === 'PENDING' ? (
                            <Badge variant="warning">PENDING</Badge>
                          ) : res.status === 'FULFILLED' ? (
                            <Badge variant="default">FULFILLED</Badge>
                          ) : (
                            <Badge variant="default">{res.status}</Badge>
                          )}
                        </td>
                        <td className="py-3.5 px-4 text-xs">
                          {res.collection_deadline ? (
                            <span className={isReady ? 'text-primary font-bold' : 'text-muted-foreground'}>
                              {new Date(res.collection_deadline).toLocaleString()}
                            </span>
                          ) : (
                            '—'
                          )}
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          {canCancel && (
                            <button
                              disabled={cancelReservationMutation.isPending}
                              onClick={() => cancelReservationMutation.mutate(res.id)}
                              className="px-3 py-1.5 rounded-xl text-xs font-semibold text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 transition"
                            >
                              Cancel
                            </button>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}

          {reservationsList.length > PAGE_SIZE && (
            <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs mt-4">
              <AppPagination
                page={resPage}
                totalPages={totalResPages}
                totalCount={reservationsList.length}
                onPageChange={setResPage}
              />
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Fines & Financial Ledger */}
      {activeTab === 'fines' && (
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-6">
          <div className="flex items-center justify-between border-b border-border pb-4">
            <div>
              <h2 className="text-lg font-bold text-foreground">Fines & Payment Ledger</h2>
              <p className="text-xs text-muted-foreground">Fine payments can be settled at the school library counter or bursar.</p>
            </div>
            <div className="text-right">
              <span className="text-xs text-muted-foreground block">Total Balance Due</span>
              <span className={`text-xl font-bold ${outstandingFineBalance > 0 ? 'text-amber-600' : 'text-primary'}`}>
                ₹{outstandingFineBalance.toFixed(2)}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-3 bg-muted/50 rounded-xl border border-border">
              <p className="text-xs text-muted-foreground">Total Assessed</p>
              <p className="text-lg font-bold text-foreground">₹{totalAssessedFines.toFixed(2)}</p>
            </div>
            <div className="p-3 bg-primary/10 rounded-xl border border-emerald-100">
              <p className="text-xs text-primary">Total Paid</p>
              <p className="text-lg font-bold text-primary">₹{totalPaidFines.toFixed(2)}</p>
            </div>
            <div className="p-3 bg-primary/10 rounded-xl border border-primary/30">
              <p className="text-xs text-primary">Total Waived</p>
              <p className="text-lg font-bold text-primary">₹{totalWaivedFines.toFixed(2)}</p>
            </div>
            <div className="p-3 bg-rose-50 rounded-xl border border-rose-100">
              <p className="text-xs text-rose-600">Outstanding Balance</p>
              <p className="text-lg font-bold text-rose-700">₹{outstandingFineBalance.toFixed(2)}</p>
            </div>
          </div>

          {finesLoading ? (
            <div className="text-center py-12 text-muted-foreground">Loading fine ledger...</div>
          ) : myFines.length === 0 ? (
            <div className="text-center py-8 text-primary font-medium text-sm">
              ✓ Good news! You have no library fines or overdue charges on record.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead>
                  <tr className="bg-muted/50 text-muted-foreground text-xs font-semibold uppercase">
                    <th className="py-3 px-4">Book Title</th>
                    <th className="py-3 px-4">Fine Reason</th>
                    <th className="py-3 px-4">Assessed</th>
                    <th className="py-3 px-4">Paid</th>
                    <th className="py-3 px-4">Waived</th>
                    <th className="py-3 px-4">Remaining Balance</th>
                    <th className="py-3 px-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {pagedFines.map((f) => (
                    <tr key={f.id} className="hover:bg-muted/50 transition">
                      <td className="py-3.5 px-4 font-semibold text-foreground">
                        {f.book_title || f.loan?.book_copy?.book?.title || 'Library Item'}
                      </td>
                      <td className="py-3.5 px-4 text-xs text-muted-foreground">
                        {f.reason}
                      </td>
                      <td className="py-3.5 px-4 text-xs font-medium text-foreground">
                        ₹{parseFloat(f.assessed_amount).toFixed(2)}
                      </td>
                      <td className="py-3.5 px-4 text-xs text-primary font-medium">
                        ₹{parseFloat(f.paid_amount).toFixed(2)}
                      </td>
                      <td className="py-3.5 px-4 text-xs text-primary font-medium">
                        ₹{parseFloat(f.waived_amount).toFixed(2)}
                      </td>
                      <td className="py-3.5 px-4 text-xs font-bold text-rose-600">
                        ₹{parseFloat(f.balance_amount).toFixed(2)}
                      </td>
                      <td className="py-3.5 px-4 text-xs">
                        {f.status === 'PAID' ? (
                          <Badge variant="success">PAID</Badge>
                        ) : f.status === 'WAIVED' ? (
                          <Badge variant="primary">WAIVED</Badge>
                        ) : (
                          <Badge variant="danger">{f.status}</Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {finesList.length > PAGE_SIZE && (
            <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs mt-4">
              <AppPagination
                page={finesPage}
                totalPages={totalFinePages}
                totalCount={finesList.length}
                onPageChange={setFinesPage}
              />
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Borrowing History */}
      {activeTab === 'history' && (
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
          <h2 className="text-lg font-bold text-foreground">Past Borrowing History</h2>
          {historyLoans.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">No past returned loans found.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead>
                  <tr className="bg-muted/50 text-muted-foreground text-xs font-semibold uppercase">
                    <th className="py-3 px-4">Book Title</th>
                    <th className="py-3 px-4">Accession No</th>
                    <th className="py-3 px-4">Issue Date</th>
                    <th className="py-3 px-4">Returned Date</th>
                    <th className="py-3 px-4">Return Condition</th>
                    <th className="py-3 px-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {pagedHistoryLoans.map((loan) => (
                    <tr key={loan.id} className="hover:bg-muted/50 transition">
                      <td className="py-3.5 px-4 font-semibold text-foreground">
                        {loan.book_title || loan.book_copy?.book?.title || 'Untitled Book'}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-xs text-muted-foreground">
                        {loan.accession_number || loan.book_copy?.accession_number || '—'}
                      </td>
                      <td className="py-3.5 px-4 text-xs text-muted-foreground">
                        {new Date(loan.issue_date).toLocaleDateString()}
                      </td>
                      <td className="py-3.5 px-4 text-xs text-muted-foreground">
                        {loan.return_date ? new Date(loan.return_date).toLocaleDateString() : '—'}
                      </td>
                      <td className="py-3.5 px-4 text-xs text-foreground">
                        {loan.condition_on_return || 'Good'}
                      </td>
                      <td className="py-3.5 px-4 text-xs">
                        <Badge variant="default">{loan.status}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {historyLoans.length > PAGE_SIZE && (
            <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs mt-4">
              <AppPagination
                page={historyPage}
                totalPages={totalHistoryPages}
                totalCount={historyLoans.length}
                onPageChange={setHistoryPage}
              />
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Catalogue Search & Reserve */}
      {activeTab === 'catalogue' && (
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-bold text-foreground">School Book Catalogue</h2>
              <p className="text-xs text-muted-foreground">Explore library titles and reserve books directly.</p>
            </div>
            <div className="flex items-center gap-3">
              <input
                type="text"
                placeholder="Search title, ISBN, author..."
                value={bookSearch}
                onChange={(e) => {
                  setBookSearch(e.target.value)
                  setCataloguePage(1)
                }}
                className="px-3.5 py-2 border border-border rounded-xl text-xs w-64 focus:outline-none focus:ring-2 focus:ring-ring"
              />
              <AppSelect
                value={categoryFilter}
                onChange={(e) => {
                  setCategoryFilter(e.target.value)
                  setCataloguePage(1)
                }}
                className="px-3.5 py-2 border border-border rounded-xl text-xs focus:outline-none focus:ring-2 focus:ring-ring"
              >
                <option value="">All Categories</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </AppSelect>
            </div>
          </div>

          {booksLoading ? (
            <div className="text-center py-12 text-muted-foreground">Loading catalogue...</div>
          ) : books.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">No books found matching your query.</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {books.map((book) => {
                const isAvailable = book.available_copies_count > 0

                return (
                  <div key={book.id} className="border border-border rounded-xl p-4 flex flex-col justify-between hover:shadow-sm transition bg-background">
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <h3 className="font-bold text-foreground text-sm line-clamp-1">{book.title}</h3>
                        <Badge variant={isAvailable ? 'success' : 'warning'}>
                          {isAvailable ? `${book.available_copies_count} Available` : 'Reserved/Out'}
                        </Badge>
                      </div>
                      <p className="text-xs text-muted-foreground line-clamp-1">
                        Authors: {book.authors?.map((a) => a.name).join(', ') || 'Unknown'}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Category: {book.category?.name || 'General'} • ISBN: {book.isbn || 'N/A'}
                      </p>
                      {book.description && (
                        <p className="text-xs text-muted-foreground line-clamp-2 mt-2">{book.description}</p>
                      )}
                    </div>

                    <div className="mt-4 pt-3 border-t border-border flex items-center justify-between">
                      <span className="text-xs text-muted-foreground">
                        Total {book.total_copies_count} physical {book.total_copies_count === 1 ? 'copy' : 'copies'}
                      </span>
                      <button
                        onClick={() => {
                          setReserveModalBook(book)
                          setReserveNotes('')
                        }}
                        className="px-3 py-1.5 bg-primary/10 text-primary text-xs font-semibold rounded-xl hover:bg-primary/15 transition border border-primary/30"
                      >
                        Reserve Book
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}

          {totalBookPages > 1 && (
            <div className="bg-background border border-border rounded-xl overflow-hidden shadow-xs mt-6">
              <AppPagination
                page={cataloguePage}
                totalPages={totalBookPages}
                totalCount={totalBooksCount}
                onPageChange={setCataloguePage}
              />
            </div>
          )}
        </div>
      )}

      {/* Tab 6: Notifications Center */}
      {activeTab === 'notifications' && (
        <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-foreground">Library Notifications & Alerts</h2>
            <p className="text-xs text-muted-foreground">Stay updated on due dates, reservations, and holds.</p>
          </div>

          {notifsLoading ? (
            <div className="text-center py-12 text-muted-foreground">Loading notifications...</div>
          ) : myNotifications.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">No library alerts or notifications.</div>
          ) : (
            <div className="divide-y divide-slate-100">
              {myNotifications.map((notif) => (
                <div
                  key={notif.id}
                  className={`py-4 flex items-start justify-between gap-4 transition ${
                    !notif.is_read ? 'bg-primary/10/40 px-3 rounded-xl' : ''
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex items-center space-x-2">
                      <span className="font-semibold text-foreground text-sm">{notif.title}</span>
                      {!notif.is_read && (
                        <span className="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-primary text-white">
                          NEW
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-muted-foreground">{notif.message}</p>
                    <p className="text-[10px] text-muted-foreground">{new Date(notif.created_at).toLocaleString()}</p>
                  </div>
                  {!notif.is_read && (
                    <button
                      onClick={() => markReadMutation.mutate(notif.id)}
                      className="px-2.5 py-1 text-xs font-medium text-muted-foreground hover:text-foreground bg-background border border-border rounded-lg shadow-2xs transition"
                    >
                      Mark as Read
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Reserve Book Modal */}
      {reserveModalBook && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
          <div className="bg-background rounded-xl max-w-md w-full p-6 shadow-xl space-y-4 border border-border">
            <h3 className="text-lg font-bold text-foreground">Reserve "{reserveModalBook.title}"</h3>
            <p className="text-xs text-muted-foreground">
              When confirmed, you will be placed in the reservation queue. Once a copy becomes available,
              you will receive an in-app notice with a collection deadline.
            </p>
            <div>
              <label className="block text-xs font-semibold text-foreground mb-1">
                Optional Notes for Librarian
              </label>
              <textarea
                rows={2}
                value={reserveNotes}
                onChange={(e) => setReserveNotes(e.target.value)}
                placeholder="e.g. For upcoming science term paper"
                className="w-full px-3 py-2 border border-border rounded-xl text-xs focus:ring-2 focus:ring-ring focus:outline-none"
              />
            </div>
            <div className="flex justify-end space-x-2 pt-2">
              <button
                onClick={() => setReserveModalBook(null)}
                className="px-4 py-2 text-xs font-semibold text-muted-foreground hover:bg-muted rounded-xl transition"
              >
                Cancel
              </button>
              <button
                disabled={reserveMutation.isPending}
                onClick={() =>
                  reserveMutation.mutate({
                    bookId: reserveModalBook.id,
                    notes: reserveNotes,
                  })
                }
                className="px-4 py-2 bg-primary text-white text-xs font-semibold rounded-xl hover:bg-primary/90 transition"
              >
                {reserveMutation.isPending ? 'Reserving...' : 'Confirm Reservation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
