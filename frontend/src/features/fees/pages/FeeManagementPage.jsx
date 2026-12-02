import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import feesApi from '../api/feesApi'
import academicsApi from '../../academics/api/academicsApi'
import { formatPaise } from '../utils/money'
import FeeHeadsTab from '../components/FeeHeadsTab'
import FeeStructuresTab from '../components/FeeStructuresTab'
import InvoiceDetailModal from '../components/InvoiceDetailModal'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
const REPORT_TYPES = [
  { key: 'collection', label: 'Collection Report' },
  { key: 'outstanding', label: 'Outstanding Report' },
  { key: 'defaulters', label: 'Defaulters (Overdue)' },
  { key: 'concessions', label: 'Concessions Report' },
  { key: 'waivers', label: 'Waivers Report' },
  { key: 'invoices', label: 'Invoices Register' },
  { key: 'receipts', label: 'Receipts Register' },
  { key: 'payment-reconciliation', label: 'Payment Reconciliation' },
]

function formatReportCell(key, value, row) {
  if (value === null || value === undefined || value === '') return '—'
  if (key === 'amount_formatted' || key === 'outstanding_formatted') return value
  if (key.endsWith('_paise') || key === 'amount' || key === 'outstanding' || key === 'collected' || key === 'billed') {
    return formatPaise(value)
  }
  if (key === 'value') {
    if (row?.type === 'FIXED') return formatPaise(value)
    if (row?.type === 'PERCENTAGE') return `${(Number(value) / 100).toFixed(2)}%`
    if (row?.type === 'FULL_EXEMPTION') return '100%'
    if (typeof value === 'number') return formatPaise(value)
    return String(value)
  }
  if (key === 'is_active') return value ? 'Active' : 'Revoked'
  if (key.endsWith('_at')) return new Date(value).toLocaleString()
  return String(value)
}

function formatColumnHeader(key) {
  return key
    .replace(/_formatted$/, '')
    .replace(/_paise$/, '')
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
}

export default function FeeManagementPage() {
  const { roles } = useAuth()
  const queryClient = useQueryClient()
  const isAdmin = roles.some((r) => ['School Admin', 'Admin'].includes(r))
  const isAccountant = roles.includes('Accountant')
  const canAdminActions = isAdmin
  const canAccountantActions = isAdmin || isAccountant

  const [activeTab, setActiveTab] = useState('invoices')
  const [selectedInvoiceId, setSelectedInvoiceId] = useState(null)
  const [selectedYearId, setSelectedYearId] = useState('')
  const [selectedClass, setSelectedClass] = useState(null)
  const [statusFilter, setStatusFilter] = useState('')
  const [search, setSearch] = useState('')
  const [invoicePage, setInvoicePage] = useState(1)
  const [paymentPage, setPaymentPage] = useState(1)
  const [receiptPage, setReceiptPage] = useState(1)
  const [reportPage, setReportPage] = useState(1)
  const [ledgerMessage, setLedgerMessage] = useState('')
  const [reportType, setReportType] = useState('collection')

  const { data: years = [] } = useQuery({
    queryKey: ['academicYears'],
    queryFn: academicsApi.getAcademicYears,
  })

  useEffect(() => {
    if (!selectedYearId && years.length > 0) {
      const active = years.find((y) => y.is_active) || years[0]
      setSelectedYearId(active.id)
    }
  }, [years, selectedYearId])

  const { data: classSummaryData, isLoading: loadingSummary } = useQuery({
    queryKey: ['ledger-class-summary', selectedYearId],
    queryFn: () => feesApi.getLedgerClassSummary(selectedYearId),
    enabled: activeTab === 'invoices' && Boolean(selectedYearId),
  })

  const { data: invoicesData, isLoading: loadingInvoices } = useQuery({
    queryKey: ['fee-invoices', selectedYearId, selectedClass?.class_id, statusFilter, search, invoicePage],
    queryFn: () =>
      feesApi.getInvoices({
        academic_year: selectedYearId || undefined,
        class_id: selectedClass?.class_id || undefined,
        status: statusFilter || undefined,
        search: search || undefined,
        page: invoicePage,
      }),
    enabled: activeTab === 'invoices' && Boolean(selectedClass),
  })

  const { data: paymentsData } = useQuery({
    queryKey: ['fee-payments', paymentPage],
    queryFn: () => feesApi.getPayments({ page: paymentPage }),
    enabled: activeTab === 'payments',
  })

  const { data: receiptsData } = useQuery({
    queryKey: ['fee-receipts', receiptPage],
    queryFn: () => feesApi.getReceipts({ page: receiptPage }),
    enabled: activeTab === 'receipts',
  })

  const { data: reportData, isLoading: loadingReport } = useQuery({
    queryKey: ['fee-report', reportType, reportPage],
    queryFn: () => feesApi.getReport(reportType, { page: reportPage }),
    enabled: activeTab === 'reports',
  })

  const generateClassMutation = useMutation({
    mutationFn: (classId) =>
      feesApi.generateLedger({ academic_year_id: selectedYearId, class_id: classId }),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['ledger-class-summary'] })
      queryClient.invalidateQueries({ queryKey: ['fee-invoices'] })
      setLedgerMessage(`Generated ${res.created_invoices} invoice(s); skipped ${res.skipped_existing} existing.`)
    },
    onError: (err) => setLedgerMessage(err.response?.data?.detail || 'Failed to generate ledger.'),
  })

  const generateSchoolMutation = useMutation({
    mutationFn: () => feesApi.generateSchoolLedger(selectedYearId),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['ledger-class-summary'] })
      queryClient.invalidateQueries({ queryKey: ['fee-invoices'] })
      const skippedNote =
        res.classes_skipped > 0
          ? ` Skipped ${res.classes_skipped} class(es) without fee structures (${res.skipped_class_names.join(', ')}).`
          : ''
      setLedgerMessage(
        `Processed ${res.classes_processed} class(es): created ${res.created_invoices} new invoice(s), skipped ${res.skipped_existing} existing.${skippedNote}`
      )
    },
    onError: (err) => setLedgerMessage(err.response?.data?.detail || 'Failed to generate school fees.'),
  })

  const classCards = classSummaryData?.classes || []
  const invoices = invoicesData?.results || invoicesData || []
  const payments = paymentsData?.results || paymentsData || []
  const receipts = receiptsData?.results || receiptsData || []

  const reportRows = reportData?.rows || []
  const reportColumns = reportRows.length > 0
    ? Object.keys(reportRows[0]).filter((k) => !k.endsWith('_id') && !(k === 'amount_paise' && 'amount_formatted' in reportRows[0]) && !(k === 'outstanding_paise' && 'outstanding_formatted' in reportRows[0]))
    : []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Fee Management</h1>
        <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
          Configure fee heads, versioned fee structures, generate class ledgers, record full payments, and view financial reports.
        </p>
      </div>

      {/* Tabs */}
      <div className="border-b border-border flex space-x-6 overflow-x-auto">
        {[
          { id: 'invoices', label: 'Invoices & Ledger' },
          { id: 'structures', label: 'Fee Structures' },
          { id: 'heads', label: 'Fee Heads' },
          { id: 'payments', label: 'Payments' },
          { id: 'receipts', label: 'Receipts' },
          { id: 'reports', label: 'Reports' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            className={`py-3 px-1 border-b-2 text-xs sm:text-sm font-semibold whitespace-nowrap cursor-pointer ${
              activeTab === t.id ? 'border-primary text-primary' : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'invoices' && (
        <div className="space-y-5">
          {/* Top Bar: Year selector + Generate Fees for Whole School */}
          <div className="bg-background p-4 rounded-2xl border border-border shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <label className="text-xs font-semibold text-muted-foreground">Academic Year:</label>
              <AppSelect
                value={selectedYearId}
                onChange={(e) => {
                  setSelectedYearId(e.target.value)
                  setSelectedClass(null)
                  setLedgerMessage('')
                }}
                className="px-3 py-2 text-xs font-semibold border border-border rounded-lg bg-background"
              >
                {years.map((y) => (
                  <option key={y.id} value={y.id}>
                    {y.name} {y.is_active ? '(Active)' : ''}
                  </option>
                ))}
              </AppSelect>
            </div>

            {canAccountantActions && (
              <Button
                type="button"
                disabled={!selectedYearId || generateSchoolMutation.isPending}
                onClick={() => generateSchoolMutation.mutate()}
              >
                {generateSchoolMutation.isPending ? 'Generating School Fees...' : 'Generate Fees for Whole School'}
              </Button>
            )}
          </div>

          {ledgerMessage && (
            <div className="p-3 bg-primary/10 border border-primary/30 rounded-xl text-xs font-semibold text-primary">
              {ledgerMessage}
            </div>
          )}

          {!selectedClass ? (
            /* Class Card Grid */
            loadingSummary ? (
              <div className="p-12 text-center text-xs text-muted-foreground bg-background rounded-2xl border border-border">
                Loading classes...
              </div>
            ) : classCards.length === 0 ? (
              <div className="p-12 text-center text-xs text-muted-foreground bg-background rounded-2xl border border-border">
                No classes found for this academic year.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {classCards.map((c) => (
                  <div
                    key={c.class_id}
                    onClick={() => {
                      setSelectedClass(c)
                      setInvoicePage(1)
                    }}
                    className="bg-background p-5 rounded-2xl border border-border shadow-xs hover:border-primary/30 hover:shadow-md transition cursor-pointer flex flex-col justify-between gap-4"
                  >
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h3 className="text-base font-bold text-foreground">{c.class_name}</h3>
                          <p className="text-xs text-muted-foreground mt-0.5">
                            Total Enrolled Students: <strong className="text-foreground">{c.total_students}</strong>
                          </p>
                        </div>
                        <Badge variant={c.is_generated ? 'success' : 'warning'}>
                          {c.is_generated ? 'Generated' : 'Not Generated'}
                        </Badge>
                      </div>

                      <div className="text-xs text-muted-foreground bg-muted/50 p-2.5 rounded-xl border border-border space-y-1">
                        <div className="flex justify-between">
                          <span>Fee Structure:</span>
                          <span className="font-semibold">
                            {c.has_fee_structure ? `Active (v${c.fee_structure_version})` : 'Not Configured'}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span>Invoices Created:</span>
                          <span className="font-semibold">{c.invoices_generated_count}</span>
                        </div>
                        {c.is_generated && (
                          <div className="flex justify-between">
                            <span>Outstanding:</span>
                            <span className="font-semibold text-rose-700">{formatPaise(c.total_outstanding_paise)}</span>
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center justify-between pt-2 border-t border-border">
                      <span className="text-xs font-semibold text-primary">View Students →</span>
                      {canAccountantActions && (
                        <Button
                          type="button"
                          variant={c.is_generated ? 'secondary' : 'primary'}
                          disabled={!c.has_fee_structure || generateClassMutation.isPending}
                          onClick={(e) => {
                            e.stopPropagation()
                            generateClassMutation.mutate(c.class_id)
                          }}
                          className="text-xs py-1.5 px-3"
                        >
                          {c.is_generated ? 'Sync Invoices' : 'Generate Invoice'}
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )
          ) : (
            /* Selected Class Enrolled Students & Invoices */
            <div className="space-y-4">
              <div className="bg-background p-4 rounded-xl border border-border flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedClass(null)
                      setSearch('')
                      setStatusFilter('')
                    }}
                    className="px-3 py-1.5 text-xs font-semibold text-foreground bg-muted hover:bg-muted rounded-lg cursor-pointer"
                  >
                    ← All Classes
                  </button>
                  <div>
                    <h3 className="text-sm font-bold text-foreground">{selectedClass.class_name} — Student Invoices</h3>
                    <p className="text-xs text-muted-foreground">{selectedClass.total_students} enrolled student(s)</p>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <AppSelect
                    value={statusFilter}
                    onChange={(e) => {
                      setStatusFilter(e.target.value)
                      setInvoicePage(1)
                    }}
                    className="px-3 py-2 text-xs border border-border rounded-lg bg-background"
                  >
                    <option value="">All Statuses</option>
                    <option value="UNPAID">Unpaid</option>
                    <option value="OVERDUE">Overdue</option>
                    <option value="FULLY_PAID">Fully Paid</option>
                    <option value="WAIVED">Waived</option>
                    <option value="CANCELLED">Cancelled</option>
                  </AppSelect>
                  <input
                    type="text"
                    placeholder="Search student or admission no..."
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value)
                      setInvoicePage(1)
                    }}
                    className="px-3 py-2 text-xs border border-border rounded-lg w-52"
                  />
                </div>
              </div>

              <div className="bg-background rounded-2xl border border-border shadow-xs overflow-hidden">
                {loadingInvoices ? (
                  <div className="p-8 text-center text-xs text-muted-foreground">Loading student invoices...</div>
                ) : invoices.length === 0 ? (
                  <div className="p-10 text-center text-xs text-muted-foreground">
                    No invoices generated for {selectedClass.class_name} yet.
                  </div>
                ) : (
                  <table className="w-full text-left text-xs text-foreground">
                    <thead className="bg-muted/50 border-b border-border uppercase text-[11px] font-bold text-muted-foreground">
                      <tr>
                        <th className="py-3 px-4">Student</th>
                        <th className="py-3 px-4">Instalment</th>
                        <th className="py-3 px-4">Due Date</th>
                        <th className="py-3 px-4">Total</th>
                        <th className="py-3 px-4">Outstanding</th>
                        <th className="py-3 px-4">Status</th>
                        <th className="py-3 px-4 text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {invoices.map((inv) => (
                        <tr key={inv.id} className="hover:bg-muted/50">
                          <td className="py-3 px-4 font-semibold text-foreground">
                            {inv.student_name} <span className="text-muted-foreground font-mono">({inv.admission_number})</span>
                          </td>
                          <td className="py-3 px-4 font-mono">#{inv.instalment_sequence}</td>
                          <td className="py-3 px-4">{inv.due_date}</td>
                          <td className="py-3 px-4">{formatPaise(inv.total_paise)}</td>
                          <td className="py-3 px-4 font-semibold text-rose-700">{formatPaise(inv.outstanding_paise)}</td>
                          <td className="py-3 px-4">
                            <Badge variant={inv.effective_status === 'FULLY_PAID' ? 'success' : inv.effective_status === 'OVERDUE' ? 'danger' : 'warning'}>
                              {inv.effective_status}
                            </Badge>
                          </td>
                          <td className="py-3 px-4 text-right">
                            <button
                              type="button"
                              onClick={() => setSelectedInvoiceId(inv.id)}
                              className="font-semibold text-primary hover:text-primary cursor-pointer"
                            >
                              Manage →
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                {invoicesData && (invoicesData.count > 0 || invoicesData.previous || invoicesData.next) && (
                  <div className="px-4 py-3 border-t border-border bg-muted/50 flex items-center justify-between text-xs text-muted-foreground">
                    <span>
                      Total: <strong className="text-foreground">{invoicesData.count ?? invoices.length}</strong> invoice(s) • Page <strong className="text-foreground">{invoicePage}</strong>
                      {invoicesData.count ? ` of ${Math.max(1, Math.ceil(invoicesData.count / 20))}` : ''}
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={!invoicesData.previous || invoicePage <= 1}
                        onClick={() => setInvoicePage((p) => Math.max(1, p - 1))}
                        className="px-3 py-1.5 rounded-lg border border-border bg-background font-semibold text-foreground hover:bg-muted disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
                      >
                        ← Previous
                      </button>
                      <button
                        type="button"
                        disabled={!invoicesData.next}
                        onClick={() => setInvoicePage((p) => p + 1)}
                        className="px-3 py-1.5 rounded-lg border border-border bg-background font-semibold text-foreground hover:bg-muted disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
                      >
                        Next →
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'structures' && <FeeStructuresTab canEdit={isAdmin} />}
      {activeTab === 'heads' && <FeeHeadsTab canEdit={isAdmin} />}

      {activeTab === 'payments' && (
        <div className="bg-background rounded-2xl border border-border shadow-xs overflow-hidden">
          <table className="w-full text-left text-xs text-foreground">
            <thead className="bg-muted/50 border-b border-border uppercase text-[11px] font-bold text-muted-foreground">
              <tr>
                <th className="py-3 px-4">Student</th>
                <th className="py-3 px-4">Method</th>
                <th className="py-3 px-4">Amount</th>
                <th className="py-3 px-4">Reference</th>
                <th className="py-3 px-4">Receipt</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {payments.map((p) => (
                <tr key={p.id}>
                  <td className="py-3 px-4 font-semibold">{p.student_name} ({p.admission_number})</td>
                  <td className="py-3 px-4">{p.method}</td>
                  <td className="py-3 px-4 font-semibold text-primary">{formatPaise(p.amount_paise)}</td>
                  <td className="py-3 px-4 font-mono">{p.reference || '—'}</td>
                  <td className="py-3 px-4">
                    {p.receipt_id && (
                      <button
                        type="button"
                        onClick={() => feesApi.downloadReceiptPdf(p.receipt_id, p.receipt_number)}
                        className="text-primary font-semibold hover:underline cursor-pointer"
                      >
                        {p.receipt_number} (PDF)
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {(paymentsData?.count > 0) && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-border bg-muted/50 text-xs text-muted-foreground">
              <span>
                Page {paymentPage} of {Math.max(1, Math.ceil((paymentsData?.count || 0) / 20))} ({paymentsData?.count} total)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={!paymentsData?.previous}
                  onClick={() => setPaymentPage((p) => Math.max(1, p - 1))}
                  className="px-3 py-1 rounded border border-border bg-background hover:bg-muted/50 disabled:opacity-40 font-medium"
                >
                  ← Previous
                </button>
                <button
                  type="button"
                  disabled={!paymentsData?.next}
                  onClick={() => setPaymentPage((p) => p + 1)}
                  className="px-3 py-1 rounded border border-border bg-background hover:bg-muted/50 disabled:opacity-40 font-medium"
                >
                  Next →
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'receipts' && (
        <div className="bg-background rounded-2xl border border-border shadow-xs overflow-hidden">
          <table className="w-full text-left text-xs text-foreground">
            <thead className="bg-muted/50 border-b border-border uppercase text-[11px] font-bold text-muted-foreground">
              <tr>
                <th className="py-3 px-4">Receipt No</th>
                <th className="py-3 px-4">Student</th>
                <th className="py-3 px-4">Amount</th>
                <th className="py-3 px-4">Method</th>
                <th className="py-3 px-4 text-right">PDF</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {receipts.map((r) => (
                <tr key={r.id}>
                  <td className="py-3 px-4 font-mono font-semibold">{r.receipt_number}</td>
                  <td className="py-3 px-4">{r.student_name} ({r.admission_number})</td>
                  <td className="py-3 px-4 font-semibold">{formatPaise(r.amount_paise)}</td>
                  <td className="py-3 px-4">{r.method}</td>
                  <td className="py-3 px-4 text-right">
                    <button
                      type="button"
                      onClick={() => feesApi.downloadReceiptPdf(r.id, r.receipt_number)}
                      className="text-primary font-semibold hover:underline cursor-pointer"
                    >
                      Download PDF ↓
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {(receiptsData?.count > 0) && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-border bg-muted/50 text-xs text-muted-foreground">
              <span>
                Page {receiptPage} of {Math.max(1, Math.ceil((receiptsData?.count || 0) / 20))} ({receiptsData?.count} total)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={!receiptsData?.previous}
                  onClick={() => setReceiptPage((p) => Math.max(1, p - 1))}
                  className="px-3 py-1 rounded border border-border bg-background hover:bg-muted/50 disabled:opacity-40 font-medium"
                >
                  ← Previous
                </button>
                <button
                  type="button"
                  disabled={!receiptsData?.next}
                  onClick={() => setReceiptPage((p) => p + 1)}
                  className="px-3 py-1 rounded border border-border bg-background hover:bg-muted/50 disabled:opacity-40 font-medium"
                >
                  Next →
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'reports' && (
        <div className="space-y-4">
          <div className="bg-background p-4 rounded-xl border border-border flex items-center justify-between gap-3 flex-wrap">
            <AppSelect
              value={reportType}
              onChange={(e) => {
                setReportType(e.target.value)
                setReportPage(1)
              }}
              className="px-3 py-2 text-xs border border-border rounded-lg bg-background font-semibold"
            >
              {REPORT_TYPES.map((rt) => (
                <option key={rt.key} value={rt.key}>{rt.label}</option>
              ))}
            </AppSelect>
            <Button type="button" variant="secondary" onClick={() => feesApi.downloadReportCsv(reportType)}>
              Export CSV ↓
            </Button>
          </div>

          {/* Summary KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-background p-4 rounded-2xl border border-border shadow-xs">
              <span className="text-xs text-muted-foreground font-semibold uppercase block">Total Records</span>
              <strong className="text-xl font-extrabold text-foreground">{reportData?.count ?? 0}</strong>
            </div>
            {reportData?.total_collected_formatted && (
              <div className="bg-background p-4 rounded-2xl border border-border shadow-xs">
                <span className="text-xs text-muted-foreground font-semibold uppercase block">Total Collected</span>
                <strong className="text-xl font-extrabold text-primary">{reportData.total_collected_formatted}</strong>
              </div>
            )}
            {reportData?.total_outstanding_formatted && (
              <div className="bg-background p-4 rounded-2xl border border-border shadow-xs">
                <span className="text-xs text-muted-foreground font-semibold uppercase block">Total Outstanding</span>
                <strong className="text-xl font-extrabold text-rose-700">{reportData.total_outstanding_formatted}</strong>
              </div>
            )}
            {reportData?.total_overdue_formatted && (
              <div className="bg-background p-4 rounded-2xl border border-border shadow-xs">
                <span className="text-xs text-muted-foreground font-semibold uppercase block">Total Overdue</span>
                <strong className="text-xl font-extrabold text-rose-700">{reportData.total_overdue_formatted}</strong>
              </div>
            )}
            {reportData?.total_waived_formatted && (
              <div className="bg-background p-4 rounded-2xl border border-border shadow-xs">
                <span className="text-xs text-muted-foreground font-semibold uppercase block">Total Waived</span>
                <strong className="text-xl font-extrabold text-primary">{reportData.total_waived_formatted}</strong>
              </div>
            )}
          </div>

          {/* User-Friendly Report Table */}
          <div className="bg-background rounded-2xl border border-border shadow-xs overflow-x-auto">
            {loadingReport ? (
              <div className="p-8 text-center text-xs text-muted-foreground">Loading report...</div>
            ) : reportRows.length === 0 ? (
              <div className="p-10 text-center text-xs text-muted-foreground">No records found for this report.</div>
            ) : (
              <table className="w-full text-left text-xs text-foreground">
                <thead className="bg-muted/50 border-b border-border uppercase text-[11px] font-bold text-muted-foreground">
                  <tr>
                    {reportColumns.map((col) => (
                      <th key={col} className="py-3 px-4 whitespace-nowrap">{formatColumnHeader(col)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {reportRows.map((row, idx) => (
                    <tr key={idx} className="hover:bg-muted/50">
                      {reportColumns.map((col) => (
                        <td key={col} className="py-3 px-4 whitespace-nowrap">
                          {formatReportCell(col, row[col], row)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            {(reportData?.count > 0) && (
              <div className="flex items-center justify-between px-4 py-3 border-t border-border bg-muted/50 text-xs text-muted-foreground">
                <span>
                  Page {reportData?.page ?? reportPage} of {reportData?.total_pages ?? 1} ({reportData?.count} total)
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={!reportData?.has_previous}
                    onClick={() => setReportPage((p) => Math.max(1, p - 1))}
                    className="px-3 py-1 rounded border border-border bg-background hover:bg-muted/50 disabled:opacity-40 font-medium"
                  >
                    ← Previous
                  </button>
                  <button
                    type="button"
                    disabled={!reportData?.has_next}
                    onClick={() => setReportPage((p) => p + 1)}
                    className="px-3 py-1 rounded border border-border bg-background hover:bg-muted/50 disabled:opacity-40 font-medium"
                  >
                    Next →
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {selectedInvoiceId && (
        <InvoiceDetailModal
          invoiceId={selectedInvoiceId}
          onClose={() => setSelectedInvoiceId(null)}
          canAdminActions={canAdminActions}
          canAccountantActions={canAccountantActions}
        />
      )}
    </div>
  )
}
