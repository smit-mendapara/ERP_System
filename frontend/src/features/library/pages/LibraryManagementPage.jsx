import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import libraryApi from '../api/libraryApi'
import Button from '@/components/ui/AppButton'
import showToast from '@/utils/toast'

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
    const [bookPage, setBookPage] = useState(1)

    const [copySearch, setCopySearch] = useState('')
    const [copyStatusFilter, setCopyStatusFilter] = useState('')
    const [copyBookFilter, setCopyBookFilter] = useState('')
    const [copyPage, setCopyPage] = useState(1)

    const [loanSearch, setLoanSearch] = useState('')
    const [loanStatusFilter, setLoanStatusFilter] = useState('ACTIVE')
    const [loanPage, setLoanPage] = useState(1)

    const [resSearch, setResSearch] = useState('')
    const [resStatusFilter, setResStatusFilter] = useState('')
    const [resPage, setResPage] = useState(1)

    const [fineSearch, setFineSearch] = useState('')
    const [fineStatusFilter, setFineStatusFilter] = useState('')
    const [fineOutstandingOnly, setFineOutstandingOnly] = useState(false)
    const [finePage, setFinePage] = useState(1)

    const [incidentSearch, setIncidentSearch] = useState('')
    const [incidentTypeFilter, setIncidentTypeFilter] = useState('')
    const [incidentPage, setIncidentPage] = useState(1)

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
    const { data: booksData } = useQuery({
        queryKey: ['library-books', bookSearch, categoryFilter, availableOnly, bookPage],
        queryFn: () =>
            libraryApi.getBooks({
                search: bookSearch,
                category: categoryFilter,
                available_only: availableOnly,
                page: bookPage,
            }),
    })
    const books = booksData?.results || (Array.isArray(booksData) ? booksData : [])
    const totalBooksCount = booksData?.count ?? books.length
    const totalBookPages = Math.ceil(totalBooksCount / 20) || 1

    // 3. Copies Query
    const { data: copiesData } = useQuery({
        queryKey: ['library-copies', copySearch, copyStatusFilter, copyBookFilter, copyPage],
        queryFn: () =>
            libraryApi.getCopies({
                search: copySearch,
                status: copyStatusFilter,
                book: copyBookFilter,
                page: copyPage,
            }),
    })
    const copies = copiesData?.results || (Array.isArray(copiesData) ? copiesData : [])
    const totalCopiesCount = copiesData?.count ?? copies.length
    const totalCopyPages = Math.ceil(totalCopiesCount / 20) || 1

    // 4. Loans Query
    const { data: loansData } = useQuery({
        queryKey: ['library-loans', loanSearch, loanStatusFilter, loanPage],
        queryFn: () =>
            libraryApi.getLoans({
                search: loanSearch,
                status: loanStatusFilter,
                page: loanPage,
            }),
    })
    const loans = loansData?.results || (Array.isArray(loansData) ? loansData : [])
    const totalLoansCount = loansData?.count ?? loans.length
    const totalLoanPages = Math.ceil(totalLoansCount / 20) || 1

    // 5. Reservations Query
    const { data: reservationsData } = useQuery({
        queryKey: ['library-reservations', resSearch, resStatusFilter, resPage],
        queryFn: () =>
            libraryApi.getReservations({
                search: resSearch,
                status: resStatusFilter,
                page: resPage,
            }),
    })
    const reservations = reservationsData?.results || (Array.isArray(reservationsData) ? reservationsData : [])
    const totalResCount = reservationsData?.count ?? reservations.length
    const totalResPages = Math.ceil(totalResCount / 20) || 1

    // 6. Fines Query
    const { data: finesData } = useQuery({
        queryKey: ['library-fines', fineSearch, fineStatusFilter, fineOutstandingOnly, finePage],
        queryFn: () =>
            libraryApi.getFines({
                search: fineSearch,
                status: fineStatusFilter,
                outstanding_only: fineOutstandingOnly,
                page: finePage,
            }),
    })
    const fines = finesData?.results || (Array.isArray(finesData) ? finesData : [])
    const totalFinesCount = finesData?.count ?? fines.length
    const totalFinePages = Math.ceil(totalFinesCount / 20) || 1

    // 7. Incidents Query
    const { data: incidentsData } = useQuery({
        queryKey: ['library-incidents', incidentSearch, incidentTypeFilter, incidentPage],
        queryFn: () =>
            libraryApi.getIncidents({
                search: incidentSearch,
                incident_type: incidentTypeFilter,
                page: incidentPage,
            }),
    })
    const incidents = incidentsData?.results || (Array.isArray(incidentsData) ? incidentsData : [])
    const totalIncidentsCount = incidentsData?.count ?? incidents.length
    const totalIncidentPages = Math.ceil(totalIncidentsCount / 20) || 1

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
                showToast.success('Book archived successfully.')
            } catch (err) {
                showToast.error(err.response?.data?.detail || 'Failed to archive book.')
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
                showToast.success('Physical copy archived successfully.')
            } catch (err) {
                showToast.error(err.response?.data?.detail || 'Failed to archive copy.')
            }
        }
    }

    const handleIssueBook = async (payload) => {
        try {
            await libraryApi.issueBook(payload)
            invalidateLibrary()
            showToast.success('Book copy issued successfully!')
        } catch (err) {
            showToast.error(err.response?.data?.detail || 'Failed to issue book.')
        }
    }

    const handleReturnBook = async (payload) => {
        try {
            await libraryApi.returnBook(payload)
            invalidateLibrary()
            showToast.success('Book copy returned successfully!')
        } catch (err) {
            showToast.error(err.response?.data?.detail || 'Failed to return book.')
        }
    }

    const handleRenewLoan = async (loan) => {
        if (window.confirm(`Renew loan for "${loan.book_title}"?`)) {
            try {
                await libraryApi.renewLoan({ loan_id: loan.id })
                invalidateLibrary()
                showToast.success('Loan renewed successfully.')
            } catch (err) {
                showToast.error(err.response?.data?.detail || 'Failed to renew loan.')
            }
        }
    }

    const handleCancelReservation = async (res) => {
        if (window.confirm(`Cancel reservation for "${res.book_title}"?`)) {
            try {
                await libraryApi.cancelReservation(res.id)
                invalidateLibrary()
                showToast.success('Reservation cancelled successfully.')
            } catch (err) {
                showToast.error(err.response?.data?.detail || 'Failed to cancel reservation.')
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
                    setSearch={(val) => {
                        setBookSearch(val)
                        setBookPage(1)
                    }}
                    categoryFilter={categoryFilter}
                    setCategoryFilter={(val) => {
                        setCategoryFilter(val)
                        setBookPage(1)
                    }}
                    availableOnly={availableOnly}
                    setAvailableOnly={(val) => {
                        setAvailableOnly(val)
                        setBookPage(1)
                    }}
                    bookPage={bookPage}
                    totalBookPages={totalBookPages}
                    totalBooksCount={totalBooksCount}
                    onBookPageChange={setBookPage}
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
                    setSearch={(val) => {
                        setCopySearch(val)
                        setCopyPage(1)
                    }}
                    statusFilter={copyStatusFilter}
                    setStatusFilter={(val) => {
                        setCopyStatusFilter(val)
                        setCopyPage(1)
                    }}
                    bookFilter={copyBookFilter}
                    setBookFilter={(val) => {
                        setCopyBookFilter(val)
                        setCopyPage(1)
                    }}
                    page={copyPage}
                    totalPages={totalCopyPages}
                    totalCount={totalCopiesCount}
                    onPageChange={setCopyPage}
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
                    setSearch={(val) => {
                        setLoanSearch(val)
                        setLoanPage(1)
                    }}
                    statusFilter={loanStatusFilter}
                    setStatusFilter={(val) => {
                        setLoanStatusFilter(val)
                        setLoanPage(1)
                    }}
                    page={loanPage}
                    totalPages={totalLoanPages}
                    totalCount={totalLoansCount}
                    onPageChange={setLoanPage}
                />
            )}

            {activeTab === 'reservations' && (
                <ReservationsTab
                    reservations={reservations}
                    onCancelReservation={handleCancelReservation}
                    search={resSearch}
                    setSearch={(val) => {
                        setResSearch(val)
                        setResPage(1)
                    }}
                    statusFilter={resStatusFilter}
                    setStatusFilter={(val) => {
                        setResStatusFilter(val)
                        setResPage(1)
                    }}
                    page={resPage}
                    totalPages={totalResPages}
                    totalCount={totalResCount}
                    onPageChange={setResPage}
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
                    setSearch={(val) => {
                        setFineSearch(val)
                        setFinePage(1)
                    }}
                    statusFilter={fineStatusFilter}
                    setStatusFilter={(val) => {
                        setFineStatusFilter(val)
                        setFinePage(1)
                    }}
                    outstandingOnly={fineOutstandingOnly}
                    setOutstandingOnly={(val) => {
                        setFineOutstandingOnly(val)
                        setFinePage(1)
                    }}
                    page={finePage}
                    totalPages={totalFinePages}
                    totalCount={totalFinesCount}
                    onPageChange={setFinePage}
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
                    setSearch={(val) => {
                        setIncidentSearch(val)
                        setIncidentPage(1)
                    }}
                    incidentTypeFilter={incidentTypeFilter}
                    setIncidentTypeFilter={(val) => {
                        setIncidentTypeFilter(val)
                        setIncidentPage(1)
                    }}
                    page={incidentPage}
                    totalPages={totalIncidentPages}
                    totalCount={totalIncidentsCount}
                    onPageChange={setIncidentPage}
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
