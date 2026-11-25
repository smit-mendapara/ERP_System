import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../auth/context/AuthContext'
import feesApi from '../api/feesApi'
import academicsApi from '../../academics/api/academicsApi'
import { formatPaise } from '../utils/money'
import FeeHeadsTab from '../components/FeeHeadsTab'
import FeeStructuresTab from '../components/FeeStructuresTab'
import InvoiceDetailModal from '../components/InvoiceDetailModal'
import Button from '../../../components/ui/Button'
import Badge from '../../../components/ui/Badge'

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

function formatReportCell(key, value) {
  if (value === null || value === undefined || value === '') return '—'
  if (key === 'amount_formatted' || key === 'outstanding_formatted') return value
  if (key.endsWith('_paise')) return formatPaise(value)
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
        <h1 className="text-2xl font-bold text-slate-900">Fee Management</h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
          Configure fee heads, versioned fee structures, generate class ledgers, record full payments, and view financial reports.
        </p>
      </div>

      {/* Tabs */}
      <div className="border-b border-slate-200 flex space-x-6 overflow-x-auto">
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
              activeTab === t.id ? 'border-indigo-600 text-indigo-600' : 'border-transparent text-slate-500 hover:text-slate-700'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'invoices' && (
        <div className="space-y-5">
          {/* Top Bar: Year selector + Generate Fees for Whole School */}
          <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <label className="text-xs font-semibold text-slate-600">Academic Year:</label>
              <select
                value={selectedYearId}
                onChange={(e) => {
                  setSelectedYearId(e.target.value)
                  setSelectedClass(null)
                  setLedgerMessage('')
                }}
                className="px-3 py-2 text-xs font-semibold border border-slate-300 rounded-lg bg-white"
              >
                {years.map((y) => (
                  <option key={y.id} value={y.id}>
                    {y.name} {y.is_active ? '(Active)' : ''}
                  </option>
                ))}
              </select>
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
            <div className="p-3 bg-indigo-50 border border-indigo-200 rounded-xl text-xs font-semibold text-indigo-900">
              {ledgerMessage}
            </div>
          )}

          {!selectedClass ? (
            /* Class Card Grid */
            loadingSummary ? (
              <div className="p-12 text-center text-xs text-slate-500 bg-white rounded-2xl border border-slate-200">
                Loading classes...
              </div>
            ) : classCards.length === 0 ? (
              <div className="p-12 text-center text-xs text-slate-500 bg-white rounded-2xl border border-slate-200">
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
                    className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs hover:border-indigo-300 hover:shadow-md transition cursor-pointer flex flex-col justify-between gap-4"
                  >
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h3 className="text-base font-bold text-slate-900">{c.class_name}</h3>
                          <p className="text-xs text-slate-500 mt-0.5">
                            Total Enrolled Students: <strong className="text-slate-800">{c.total_students}</strong>
                          </p>
                        </div>
                        <Badge variant={c.is_generated ? 'success' : 'warning'}>
                          {c.is_generated ? 'Generated' : 'Not Generated'}
                        </Badge>
                      </div>

                      <div className="text-xs text-slate-600 bg-slate-50 p-2.5 rounded-xl border border-slate-100 space-y-1">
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

                    <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                      <span className="text-xs font-semibold text-indigo-600">View Students →</span>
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
              <div className="bg-white p-4 rounded-xl border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedClass(null)
                      setSearch('')
                      setStatusFilter('')
                    }}
                    className="px-3 py-1.5 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg cursor-pointer"
                  >
                    ← All Classes
                  </button>
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">{selectedClass.class_name} — Student Invoices</h3>
                    <p className="text-xs text-slate-500">{selectedClass.total_students} enrolled student(s)</p>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <select
                    value={statusFilter}
                    onChange={(e) => {
                      setStatusFilter(e.target.value)
                      setInvoicePage(1)
                    }}
                    className="px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="">All Statuses</option>
                    <option value="UNPAID">Unpaid</option>
                    <option value="OVERDUE">Overdue</option>
                    <option value="FULLY_PAID">Fully Paid</option>
                    <option value="WAIVED">Waived</option>
                    <option value="CANCELLED">Cancelled</option>
                  </select>
                  <input
                    type="text"
                    placeholder="Search student or admission no..."
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value)
                      setInvoicePage(1)
                    }}
                    className="px-3 py-2 text-xs border border-slate-300 rounded-lg w-52"
                  />
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
                {loadingInvoices ? (
                  <div className="p-8 text-center text-xs text-slate-500">Loading student invoices...</div>
                ) : invoices.length === 0 ? (
                  <div className="p-10 text-center text-xs text-slate-500">
                    No invoices generated for {selectedClass.class_name} yet.
                  </div>
                ) : (
                  <table className="w-full text-left text-xs text-slate-700">
                    <thead className="bg-slate-50 border-b border-slate-200 uppercase text-[11px] font-bold text-slate-500">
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
                        <tr key={inv.id} className="hover:bg-slate-50">
                          <td className="py-3 px-4 font-semibold text-slate-900">
                            {inv.student_name} <span className="text-slate-400 font-mono">({inv.admission_number})</span>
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
                              className="font-semibold text-indigo-600 hover:text-indigo-800 cursor-pointer"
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
                  <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex items-center justify-between text-xs text-slate-600">
                    <span>
                      Total: <strong className="text-slate-900">{invoicesData.count ?? invoices.length}</strong> invoice(s) • Page <strong className="text-slate-900">{invoicePage}</strong>
                      {invoicesData.count ? ` of ${Math.max(1, Math.ceil(invoicesData.count / 20))}` : ''}
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={!invoicesData.previous || invoicePage <= 1}
                        onClick={() => setInvoicePage((p) => Math.max(1, p - 1))}
                        className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
                      >
                        ← Previous
                      </button>
                      <button
                        type="button"
                        disabled={!invoicesData.next}
                        onClick={() => setInvoicePage((p) => p + 1)}
                        className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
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
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <table className="w-full text-left text-xs text-slate-700">
            <thead className="bg-slate-50 border-b border-slate-200 uppercase text-[11px] font-bold text-slate-500">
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
                  <td className="py-3 px-4 font-semibold text-emerald-700">{formatPaise(p.amount_paise)}</td>
                  <td className="py-3 px-4 font-mono">{p.reference || '—'}</td>
                  <td className="py-3 px-4">
                    {p.receipt_id && (
                      <button
                        type="button"
                        onClick={() => feesApi.downloadReceiptPdf(p.receipt_id, p.receipt_number)}
                        className="text-indigo-600 font-semibold hover:underline cursor-pointer"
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
            <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100 bg-slate-50/50 text-xs text-slate-600">
              <span>
                Page {paymentPage} of {Math.max(1, Math.ceil((paymentsData?.count || 0) / 20))} ({paymentsData?.count} total)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={!paymentsData?.previous}
                  onClick={() => setPaymentPage((p) => Math.max(1, p - 1))}
                  className="px-3 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 font-medium"
                >
                  ← Previous
                </button>
                <button
                  type="button"
                  disabled={!paymentsData?.next}
                  onClick={() => setPaymentPage((p) => p + 1)}
                  className="px-3 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 font-medium"
                >
                  Next →
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'receipts' && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <table className="w-full text-left text-xs text-slate-700">
            <thead className="bg-slate-50 border-b border-slate-200 uppercase text-[11px] font-bold text-slate-500">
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
                      className="text-indigo-600 font-semibold hover:underline cursor-pointer"
                    >
                      Download PDF ↓
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {(receiptsData?.count > 0) && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100 bg-slate-50/50 text-xs text-slate-600">
              <span>
                Page {receiptPage} of {Math.max(1, Math.ceil((receiptsData?.count || 0) / 20))} ({receiptsData?.count} total)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={!receiptsData?.previous}
                  onClick={() => setReceiptPage((p) => Math.max(1, p - 1))}
                  className="px-3 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 font-medium"
                >
                  ← Previous
                </button>
                <button
                  type="button"
                  disabled={!receiptsData?.next}
                  onClick={() => setReceiptPage((p) => p + 1)}
                  className="px-3 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 font-medium"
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
          <div className="bg-white p-4 rounded-xl border border-slate-200 flex items-center justify-between gap-3 flex-wrap">
            <select
              value={reportType}
              onChange={(e) => {
                setReportType(e.target.value)
                setReportPage(1)
              }}
              className="px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white font-semibold"
            >
              {REPORT_TYPES.map((rt) => (
                <option key={rt.key} value={rt.key}>{rt.label}</option>
              ))}
            </select>
            <Button type="button" variant="secondary" onClick={() => feesApi.downloadReportCsv(reportType)}>
              Export CSV ↓
            </Button>
          </div>

          {/* Summary KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs">
              <span className="text-xs text-slate-400 font-semibold uppercase block">Total Records</span>
              <strong className="text-xl font-extrabold text-slate-900">{reportData?.count ?? 0}</strong>
            </div>
            {reportData?.total_collected_formatted && (
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs">
                <span className="text-xs text-slate-400 font-semibold uppercase block">Total Collected</span>
                <strong className="text-xl font-extrabold text-emerald-700">{reportData.total_collected_formatted}</strong>
              </div>
            )}
            {reportData?.total_outstanding_formatted && (
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs">
                <span className="text-xs text-slate-400 font-semibold uppercase block">Total Outstanding</span>
                <strong className="text-xl font-extrabold text-rose-700">{reportData.total_outstanding_formatted}</strong>
              </div>
            )}
            {reportData?.total_overdue_formatted && (
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs">
                <span className="text-xs text-slate-400 font-semibold uppercase block">Total Overdue</span>
                <strong className="text-xl font-extrabold text-rose-700">{reportData.total_overdue_formatted}</strong>
              </div>
            )}
            {reportData?.total_waived_formatted && (
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs">
                <span className="text-xs text-slate-400 font-semibold uppercase block">Total Waived</span>
                <strong className="text-xl font-extrabold text-indigo-700">{reportData.total_waived_formatted}</strong>
              </div>
            )}
          </div>

          {/* User-Friendly Report Table */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-x-auto">
            {loadingReport ? (
              <div className="p-8 text-center text-xs text-slate-500">Loading report...</div>
            ) : reportRows.length === 0 ? (
              <div className="p-10 text-center text-xs text-slate-500">No records found for this report.</div>
            ) : (
              <table className="w-full text-left text-xs text-slate-700">
                <thead className="bg-slate-50 border-b border-slate-200 uppercase text-[11px] font-bold text-slate-500">
                  <tr>
                    {reportColumns.map((col) => (
                      <th key={col} className="py-3 px-4 whitespace-nowrap">{formatColumnHeader(col)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {reportRows.map((row, idx) => (
                    <tr key={idx} className="hover:bg-slate-50">
                      {reportColumns.map((col) => (
                        <td key={col} className="py-3 px-4 whitespace-nowrap">
                          {formatReportCell(col, row[col])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            {(reportData?.count > 0) && (
              <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100 bg-slate-50/50 text-xs text-slate-600">
                <span>
                  Page {reportData?.page ?? reportPage} of {reportData?.total_pages ?? 1} ({reportData?.count} total)
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={!reportData?.has_previous}
                    onClick={() => setReportPage((p) => Math.max(1, p - 1))}
                    className="px-3 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 font-medium"
                  >
                    ← Previous
                  </button>
                  <button
                    type="button"
                    disabled={!reportData?.has_next}
                    onClick={() => setReportPage((p) => p + 1)}
                    className="px-3 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40 font-medium"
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
