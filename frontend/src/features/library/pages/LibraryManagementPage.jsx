import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import libraryApi from '../api/libraryApi'
import Button from '@/components/ui/AppButton'

import LibraryDashboardTab from '../components/LibraryDashboardTab'
import CatalogueTab from '../components/CatalogueTab'
import PhysicalCopiesTab from '../components/PhysicalCopiesTab'
import IssueReturnTab from '../components/IssueReturnTab'
import ActiveLoansTab from '../components/ActiveLoansTab'
import ReservationsTab from '../components/ReservationsTab'
import FinesTab from '../components/FinesTab'
import LostDamagedTab from '../components/LostDamagedTab'
import StockVerificationTab from '../components/StockVerificationTab'
import SettingsAndRulesTab from '../components/SettingsAndRulesTab'
import LibraryReportsTab from '../components/LibraryReportsTab'

import AddEditBookModal from '../components/AddEditBookModal'
import AddCopyModal from '../components/AddCopyModal'
import RecordPaymentModal from '../components/RecordPaymentModal'
import RecordWaiverModal from '../components/RecordWaiverModal'
import MarkLostDamagedModal from '../components/MarkLostDamagedModal'
import ResolveIncidentModal from '../components/ResolveIncidentModal'
import BarcodePrintModal from '../components/BarcodePrintModal'

export default function LibraryManagementPage() {
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState('dashboard')

  // Search & filter states
  const [bookSearch, setBookSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [availableOnly, setAvailableOnly] = useState(false)

  const [copySearch, setCopySearch] = useState('')
  const [copyStatusFilter, setCopyStatusFilter] = useState('')
  const [copyBookFilter, setCopyBookFilter] = useState('')

  const [loanSearch, setLoanSearch] = useState('')
  const [loanStatusFilter, setLoanStatusFilter] = useState('ACTIVE')

  const [resSearch, setResSearch] = useState('')
  const [resStatusFilter, setResStatusFilter] = useState('')

  const [fineSearch, setFineSearch] = useState('')
  const [fineStatusFilter, setFineStatusFilter] = useState('')
  const [fineOutstandingOnly, setFineOutstandingOnly] = useState(false)

  const [incidentSearch, setIncidentSearch] = useState('')
  const [incidentTypeFilter, setIncidentTypeFilter] = useState('')

  const [activeStockSessionId, setActiveStockSessionId] = useState(null)

  // Modals state
  const [addBookModalOpen, setAddBookModalOpen] = useState(false)
  const [editingBook, setEditingBook] = useState(null)

  const [addCopyModalOpen, setAddCopyModalOpen] = useState(false)
  const [preselectedBookForCopy, setPreselectedBookForCopy] = useState(null)

  const [paymentModalOpen, setPaymentModalOpen] = useState(false)
  const [selectedFineForPayment, setSelectedFineForPayment] = useState(null)

  const [waiverModalOpen, setWaiverModalOpen] = useState(false)
  const [selectedFineForWaiver, setSelectedFineForWaiver] = useState(null)

  const [reportModalOpen, setReportModalOpen] = useState(false)
  const [resolveModalOpen, setResolveModalOpen] = useState(false)
  const [selectedIncidentForResolve, setSelectedIncidentForResolve] = useState(null)

  const [barcodePrintModalOpen, setBarcodePrintModalOpen] = useState(false)
  const [selectedCopyForPrint, setSelectedCopyForPrint] = useState(null)

  // 1. Metrics Query
  const { data: metrics } = useQuery({
    queryKey: ['library-metrics'],
    queryFn: libraryApi.getDashboardMetrics,
    refetchInterval: 30000,
  })

  // 2. Books Query
  const { data: books = [] } = useQuery({
    queryKey: ['library-books', bookSearch, categoryFilter, availableOnly],
    queryFn: () =>
      libraryApi.getBooks({
        search: bookSearch,
        category: categoryFilter,
        available_only: availableOnly,
      }),
  })

  // 3. Copies Query
  const { data: copies = [] } = useQuery({
    queryKey: ['library-copies', copySearch, copyStatusFilter, copyBookFilter],
    queryFn: () =>
      libraryApi.getCopies({
        search: copySearch,
        status: copyStatusFilter,
        book: copyBookFilter,
      }),
  })

  // 4. Loans Query
  const { data: loans = [] } = useQuery({
    queryKey: ['library-loans', loanSearch, loanStatusFilter],
    queryFn: () =>
      libraryApi.getLoans({
        search: loanSearch,
        status: loanStatusFilter,
      }),
  })

  // 5. Reservations Query
  const { data: reservations = [] } = useQuery({
    queryKey: ['library-reservations', resSearch, resStatusFilter],
    queryFn: () =>
      libraryApi.getReservations({
        search: resSearch,
        status: resStatusFilter,
      }),
  })

  // 6. Fines Query
  const { data: fines = [] } = useQuery({
    queryKey: ['library-fines', fineSearch, fineStatusFilter, fineOutstandingOnly],
    queryFn: () =>
      libraryApi.getFines({
        search: fineSearch,
        status: fineStatusFilter,
        outstanding_only: fineOutstandingOnly,
      }),
  })

  // 7. Incidents Query
  const { data: incidents = [] } = useQuery({
    queryKey: ['library-incidents', incidentSearch, incidentTypeFilter],
    queryFn: () =>
      libraryApi.getIncidents({
        search: incidentSearch,
        incident_type: incidentTypeFilter,
      }),
  })

  // 8. Masters
  const { data: categories = [] } = useQuery({
    queryKey: ['library-categories'],
    queryFn: libraryApi.getCategories,
  })
  const { data: authors = [] } = useQuery({
    queryKey: ['library-authors'],
    queryFn: libraryApi.getAuthors,
  })
  const { data: publishers = [] } = useQuery({
    queryKey: ['library-publishers'],
    queryFn: libraryApi.getPublishers,
  })

  // 9. Rules & Settings
  const { data: rules = [] } = useQuery({
    queryKey: ['library-rules'],
    queryFn: libraryApi.getRules,
  })
  const { data: settings = {} } = useQuery({
    queryKey: ['library-settings'],
    queryFn: libraryApi.getSettings,
  })
  const { data: librarians = [] } = useQuery({
    queryKey: ['library-librarians'],
    queryFn: libraryApi.getLibrarians,
  })

  // 10. Stock Verification Sessions
  const { data: stockSessions = [] } = useQuery({
    queryKey: ['library-stock-sessions'],
    queryFn: libraryApi.getStockVerifications,
  })
  const { data: activeStockSession } = useQuery({
    queryKey: ['library-stock-detail', activeStockSessionId],
    queryFn: () => libraryApi.getStockVerification(activeStockSessionId),
    enabled: Boolean(activeStockSessionId),
  })

  // Mutations
  const invalidateLibrary = () => {
    queryClient.invalidateQueries({ queryKey: ['library-metrics'] })
    queryClient.invalidateQueries({ queryKey: ['library-books'] })
    queryClient.invalidateQueries({ queryKey: ['library-copies'] })
    queryClient.invalidateQueries({ queryKey: ['library-loans'] })
    queryClient.invalidateQueries({ queryKey: ['library-reservations'] })
    queryClient.invalidateQueries({ queryKey: ['library-fines'] })
    queryClient.invalidateQueries({ queryKey: ['library-incidents'] })
  }

  const handleCreateOrUpdateBook = async (payload) => {
    if (editingBook) {
      await libraryApi.updateBook(editingBook.id, payload)
    } else {
      await libraryApi.createBook(payload)
    }
    invalidateLibrary()
  }

  const handleArchiveBook = async (book) => {
    if (window.confirm(`Are you sure you want to archive book "${book.title}"?`)) {
      try {
        await libraryApi.archiveBook(book.id)
        invalidateLibrary()
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to archive book.')
      }
    }
  }

  const handleCreateCopy = async (payload) => {
    await libraryApi.createCopy(payload)
    invalidateLibrary()
  }

  const handleArchiveCopy = async (copy) => {
    if (window.confirm(`Are you sure you want to archive physical copy "${copy.accession_number}"?`)) {
      try {
        await libraryApi.archiveCopy(copy.id)
        invalidateLibrary()
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to archive copy.')
      }
    }
  }

  const handleIssueBook = async (payload) => {
    try {
      await libraryApi.issueBook(payload)
      invalidateLibrary()
      alert('Book copy issued successfully!')
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to issue book.')
    }
  }

  const handleReturnBook = async (payload) => {
    try {
      await libraryApi.returnBook(payload)
      invalidateLibrary()
      alert('Book copy returned successfully!')
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to return book.')
    }
  }

  const handleRenewLoan = async (loan) => {
    if (window.confirm(`Renew loan for "${loan.book_title}"?`)) {
      try {
        await libraryApi.renewLoan({ loan_id: loan.id })
        invalidateLibrary()
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to renew loan.')
      }
    }
  }

  const handleCancelReservation = async (res) => {
    if (window.confirm(`Cancel reservation for "${res.book_title}"?`)) {
      try {
        await libraryApi.cancelReservation(res.id)
        invalidateLibrary()
      } catch (err) {
        alert(err.response?.data?.detail || 'Failed to cancel reservation.')
      }
    }
  }

  const handlePayFine = async (payload) => {
    await libraryApi.payFine(payload)
    invalidateLibrary()
  }

  const handleWaiveFine = async (payload) => {
    await libraryApi.waiveFine(payload)
    invalidateLibrary()
  }

  const handleReportIncident = async (payload) => {
    await libraryApi.reportIncident(payload)
    invalidateLibrary()
  }

  const handleResolveIncident = async (payload) => {
    await libraryApi.resolveIncident(payload)
    invalidateLibrary()
  }

  const handleStartStockSession = async (payload) => {
    const session = await libraryApi.startStockVerification(payload)
    queryClient.invalidateQueries({ queryKey: ['library-stock-sessions'] })
    setActiveStockSessionId(session.id)
  }

  const handleScanStockBarcode = async (sessionId, barcode) => {
    const item = await libraryApi.scanStockBarcode(sessionId, { barcode })
    queryClient.invalidateQueries({ queryKey: ['library-stock-detail', sessionId] })
    return item
  }

  const handleFinalizeStockSession = async (sessionId) => {
    if (window.confirm('Finalize audit session? Unscanned copies will be flagged as Missing.')) {
      await libraryApi.finalizeStockVerification(sessionId)
      queryClient.invalidateQueries({ queryKey: ['library-stock-sessions'] })
      queryClient.invalidateQueries({ queryKey: ['library-stock-detail', sessionId] })
    }
  }

  const navTabs = [
    { id: 'dashboard', label: '1. Dashboard' },
    { id: 'issue-return', label: '2. Issue & Return' },
    { id: 'catalogue', label: '3. Book Catalogue' },
    { id: 'copies', label: '4. Physical Copies' },
    { id: 'loans', label: '5. Active Loans' },
    { id: 'reservations', label: '6. Reservations' },
    { id: 'fines', label: '7. Fines Ledger' },
    { id: 'lost-damaged', label: '8. Lost & Damaged' },
    { id: 'stock-verification', label: '9. Stock Verification' },
    { id: 'settings-rules', label: '10. Rules & Settings' },
    { id: 'reports', label: '11. Reports & Export' },
  ]

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Library Management</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Physical book catalogue, copy inventory, circulation, barcode scanning, reservations, and fine accounting.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {activeTab === 'catalogue' && (
            <Button onClick={() => { setEditingBook(null); setAddBookModalOpen(true) }}>
              + Add Title
            </Button>
          )}
          {activeTab === 'copies' && (
            <Button onClick={() => { setPreselectedBookForCopy(null); setAddCopyModalOpen(true) }}>
              + Add Physical Copy
            </Button>
          )}
        </div>
      </div>

      {/* Main Tabs Navigation */}
      <div className="border-b border-border">
        <nav className="flex space-x-6 overflow-x-auto custom-scrollbar" aria-label="Tabs">
          {navTabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`py-3 px-1 border-b-2 font-medium text-sm transition-colors cursor-pointer whitespace-nowrap ${activeTab === tab.id
                  ? 'border-primary text-primary font-semibold'
                  : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
                }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Panels */}
      {activeTab === 'dashboard' && (
        <LibraryDashboardTab metrics={metrics} onNavigateTab={setActiveTab} />
      )}

      {activeTab === 'issue-return' && (
        <IssueReturnTab
          onIssue={handleIssueBook}
          onReturn={handleReturnBook}
          onLookupBorrower={libraryApi.lookupBorrower}
          onLookupCopy={(identifier) => libraryApi.lookupCopy({ barcode: identifier, accession: identifier })}
        />
      )}

      {activeTab === 'catalogue' && (
        <CatalogueTab
          books={books}
          categories={categories}
          authors={authors}
          publishers={publishers}
          onAddBook={() => {
            setEditingBook(null)
            setAddBookModalOpen(true)
          }}
          onEditBook={(b) => {
            setEditingBook(b)
            setAddBookModalOpen(true)
          }}
          onArchiveBook={handleArchiveBook}
          onViewCopies={(b) => {
            setCopyBookFilter(b.id)
            setActiveTab('copies')
          }}
          search={bookSearch}
          setSearch={setBookSearch}
          categoryFilter={categoryFilter}
          setCategoryFilter={setCategoryFilter}
          availableOnly={availableOnly}
          setAvailableOnly={setAvailableOnly}
        />
      )}

      {activeTab === 'copies' && (
        <PhysicalCopiesTab
          copies={copies}
          books={books}
          onAddCopy={() => {
            setPreselectedBookForCopy(null)
            setAddCopyModalOpen(true)
          }}
          onEditCopy={(c) => {
            // Edit copy
          }}
          onArchiveCopy={handleArchiveCopy}
          onPrintBarcode={(c) => {
            setSelectedCopyForPrint(c)
            setBarcodePrintModalOpen(true)
          }}
          search={copySearch}
          setSearch={setCopySearch}
          statusFilter={copyStatusFilter}
          setStatusFilter={setCopyStatusFilter}
          bookFilter={copyBookFilter}
          setBookFilter={setCopyBookFilter}
        />
      )}

      {activeTab === 'loans' && (
        <ActiveLoansTab
          loans={loans}
          onRenewLoan={handleRenewLoan}
          onReturnLoan={(loan) => {
            setActiveTab('issue-return')
          }}
          search={loanSearch}
          setSearch={setLoanSearch}
          statusFilter={loanStatusFilter}
          setStatusFilter={setLoanStatusFilter}
        />
      )}

      {activeTab === 'reservations' && (
        <ReservationsTab
          reservations={reservations}
          onCancelReservation={handleCancelReservation}
          search={resSearch}
          setSearch={setResSearch}
          statusFilter={resStatusFilter}
          setStatusFilter={setResStatusFilter}
        />
      )}

      {activeTab === 'fines' && (
        <FinesTab
          fines={fines}
          onOpenPaymentModal={(f) => {
            setSelectedFineForPayment(f)
            setPaymentModalOpen(true)
          }}
          onOpenWaiverModal={(f) => {
            setSelectedFineForWaiver(f)
            setWaiverModalOpen(true)
          }}
          search={fineSearch}
          setSearch={setFineSearch}
          statusFilter={fineStatusFilter}
          setStatusFilter={setFineStatusFilter}
          outstandingOnly={fineOutstandingOnly}
          setOutstandingOnly={setFineOutstandingOnly}
        />
      )}

      {activeTab === 'lost-damaged' && (
        <LostDamagedTab
          incidents={incidents}
          onOpenReportModal={() => setReportModalOpen(true)}
          onOpenResolveModal={(inc) => {
            setSelectedIncidentForResolve(inc)
            setResolveModalOpen(true)
          }}
          search={incidentSearch}
          setSearch={setIncidentSearch}
          incidentTypeFilter={incidentTypeFilter}
          setIncidentTypeFilter={setIncidentTypeFilter}
        />
      )}

      {activeTab === 'stock-verification' && (
        <StockVerificationTab
          sessions={stockSessions}
          activeSession={activeStockSession}
          onStartSession={handleStartStockSession}
          onScanBarcode={handleScanStockBarcode}
          onFinalizeSession={handleFinalizeStockSession}
          onSelectSession={setActiveStockSessionId}
        />
      )}

      {activeTab === 'settings-rules' && (
        <SettingsAndRulesTab
          rules={rules}
          settings={settings}
          librarians={librarians}
          onUpdateRule={async (type, data) => {
            await libraryApi.updateRule(type, data)
            queryClient.invalidateQueries({ queryKey: ['library-rules'] })
          }}
          onUpdateSettings={async (data) => {
            await libraryApi.updateSettings(data)
            queryClient.invalidateQueries({ queryKey: ['library-settings'] })
          }}
        />
      )}

      {activeTab === 'reports' && (
        <LibraryReportsTab />
      )}

      {/* Modals */}
      <AddEditBookModal
        isOpen={addBookModalOpen}
        onClose={() => setAddBookModalOpen(false)}
        onSubmit={handleCreateOrUpdateBook}
        initialBook={editingBook}
        categories={categories}
        authors={authors}
        publishers={publishers}
      />

      <AddCopyModal
        isOpen={addCopyModalOpen}
        onClose={() => setAddCopyModalOpen(false)}
        onSubmit={handleCreateCopy}
        books={books}
        preselectedBook={preselectedBookForCopy}
      />

      <RecordPaymentModal
        isOpen={paymentModalOpen}
        onClose={() => setPaymentModalOpen(false)}
        onSubmit={handlePayFine}
        fine={selectedFineForPayment}
      />

      <RecordWaiverModal
        isOpen={waiverModalOpen}
        onClose={() => setWaiverModalOpen(false)}
        onSubmit={handleWaiveFine}
        fine={selectedFineForWaiver}
      />

      <MarkLostDamagedModal
        isOpen={reportModalOpen}
        onClose={() => setReportModalOpen(false)}
        onSubmit={handleReportIncident}
        copies={copies}
      />

      <ResolveIncidentModal
        isOpen={resolveModalOpen}
        onClose={() => setResolveModalOpen(false)}
        onSubmit={handleResolveIncident}
        incident={selectedIncidentForResolve}
      />

      <BarcodePrintModal
        isOpen={barcodePrintModalOpen}
        onClose={() => setBarcodePrintModalOpen(false)}
        copy={selectedCopyForPrint}
      />
    </div>
  )
}
