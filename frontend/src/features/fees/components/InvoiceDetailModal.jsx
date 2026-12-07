import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import feesApi from '../api/feesApi'
import showToast from '@/utils/toast'
import { formatPaise, rupeesInputToPaise } from '../utils/money'
import Modal from '@/components/ui/AppModal'
import Button from '@/components/ui/AppButton'
import Badge from '@/components/ui/AppBadge'

import AppSelect from '@/components/ui/AppSelect'
export default function InvoiceDetailModal({ invoiceId, onClose, canAdminActions, canAccountantActions }) {
  const queryClient = useQueryClient()
  const [actionPanel, setActionPanel] = useState('') // 'manual' | 'late_fee' | 'waiver' | 'concession' | 'cancel'
  const [method, setMethod] = useState('CASH')
  const [reference, setReference] = useState('')
  const [note, setNote] = useState('')
  const [amountRupees, setAmountRupees] = useState('')
  const [reason, setReason] = useState('')
  const [concessionType, setConcessionType] = useState('FIXED')
  const [concessionValue, setConcessionValue] = useState('')
  const [confirmManualOpen, setConfirmManualOpen] = useState(false)

  const { data: invoice, isLoading } = useQuery({
    queryKey: ['fee-invoice', invoiceId],
    queryFn: () => feesApi.getInvoice(invoiceId),
    enabled: Boolean(invoiceId),
  })

  const refreshAll = () => {
    queryClient.invalidateQueries({ queryKey: ['fee-invoice', invoiceId] })
    queryClient.invalidateQueries({ queryKey: ['fee-invoices'] })
    queryClient.invalidateQueries({ queryKey: ['fee-payments'] })
    queryClient.invalidateQueries({ queryKey: ['fee-receipts'] })
  }

  const manualPayMutation = useMutation({
    mutationFn: () => feesApi.recordManualPayment(invoiceId, { method, reference, note }),
    onSuccess: () => {
      refreshAll()
      setConfirmManualOpen(false)
      setActionPanel('')
      showToast.success('Manual payment recorded successfully.')
    },
    onError: (err) => showToast.error(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed to record payment.')),
  })

  const lateFeeMutation = useMutation({
    mutationFn: () => feesApi.addLateFee(invoiceId, { amount_paise: rupeesInputToPaise(amountRupees), note }),
    onSuccess: () => {
      refreshAll()
      setActionPanel('')
      setAmountRupees('')
      setNote('')
      showToast.success('Late fee added to invoice.')
    },
    onError: (err) => showToast.error(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed to add late fee.')),
  })

  const waiverMutation = useMutation({
    mutationFn: () => feesApi.applyWaiver(invoiceId, { amount_paise: rupeesInputToPaise(amountRupees), reason }),
    onSuccess: () => {
      refreshAll()
      setActionPanel('')
      setAmountRupees('')
      setReason('')
      showToast.success('Waiver applied successfully.')
    },
    onError: (err) => showToast.error(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed to apply waiver.')),
  })

  const concessionMutation = useMutation({
    mutationFn: () =>
      feesApi.applyConcession(invoiceId, {
        type: concessionType,
        value:
          concessionType === 'FIXED'
            ? rupeesInputToPaise(concessionValue)
            : concessionType === 'PERCENTAGE'
            ? Math.round(Number(concessionValue || 0) * 100)
            : 0,
        reason,
      }),
    onSuccess: () => {
      refreshAll()
      setActionPanel('')
      setConcessionValue('')
      setReason('')
      showToast.success('Concession applied successfully.')
    },
    onError: (err) => showToast.error(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed to apply concession.')),
  })

  const cancelMutation = useMutation({
    mutationFn: () => feesApi.cancelInvoice(invoiceId, reason),
    onSuccess: () => {
      refreshAll()
      setActionPanel('')
      setReason('')
      showToast.success('Invoice cancelled.')
    },
    onError: (err) => showToast.error(err.response?.data?.detail || JSON.stringify(err.response?.data || 'Failed to cancel invoice.')),
  })

  if (!invoiceId) return null
  const isPayable = invoice && ['UNPAID', 'OVERDUE'].includes(invoice.effective_status)

  return (
    <Modal isOpen={Boolean(invoiceId)} onClose={onClose} title="Invoice Details" size="lg">
      {isLoading || !invoice ? (
        <div className="p-8 text-center text-xs text-muted-foreground">Loading invoice...</div>
      ) : (
        <div className="space-y-4 text-xs">
          <div className="bg-muted/50 p-4 rounded-xl border border-border flex items-center justify-between">
            <div>
              <p className="font-bold text-sm text-foreground">
                {invoice.student_name} ({invoice.admission_number})
              </p>
              <p className="text-muted-foreground">
                {invoice.class_name} • {invoice.academic_year_name} • Instalment #{invoice.instalment_sequence} (v{invoice.structure_version_number})
              </p>
            </div>
            <Badge variant={invoice.effective_status === 'FULLY_PAID' ? 'success' : invoice.effective_status === 'OVERDUE' ? 'danger' : 'warning'}>
              {invoice.effective_status}
            </Badge>
          </div>

          <table className="w-full border border-border rounded-lg overflow-hidden">
            <thead className="bg-muted/50 border-b border-border text-[11px] uppercase text-muted-foreground">
              <tr>
                <th className="py-2 px-3 text-left">Fee Head</th>
                <th className="py-2 px-3 text-right">Gross</th>
                <th className="py-2 px-3 text-right">Concession</th>
                <th className="py-2 px-3 text-right">Net</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {invoice.lines?.map((l) => (
                <tr key={l.id}>
                  <td className="py-2 px-3 font-medium">{l.fee_head_name}</td>
                  <td className="py-2 px-3 text-right">{formatPaise(l.amount_paise)}</td>
                  <td className="py-2 px-3 text-right text-primary">-{formatPaise(l.concession_paise)}</td>
                  <td className="py-2 px-3 text-right font-semibold">{formatPaise(l.net_paise)}</td>
                </tr>
              ))}
              {invoice.late_fee_paise > 0 && (
                <tr>
                  <td className="py-2 px-3 font-medium text-amber-700">Late Fee</td>
                  <td className="py-2 px-3 text-right">{formatPaise(invoice.late_fee_paise)}</td>
                  <td className="py-2 px-3 text-right">—</td>
                  <td className="py-2 px-3 text-right font-semibold">{formatPaise(invoice.late_fee_paise)}</td>
                </tr>
              )}
              {invoice.concession_paise > 0 && (
                <tr>
                  <td className="py-2 px-3 font-medium text-primary" colSpan={3}>Concession (Deducted from Total)</td>
                  <td className="py-2 px-3 text-right font-semibold text-primary">-{formatPaise(invoice.concession_paise)}</td>
                </tr>
              )}
            </tbody>
          </table>

          <div className="grid grid-cols-4 gap-2 bg-muted/50 p-3 rounded-xl border border-border text-center">
            <div>
              <span className="text-muted-foreground block">Total</span>
              <strong className="text-foreground">{formatPaise(invoice.total_paise)}</strong>
            </div>
            <div>
              <span className="text-muted-foreground block">Waived</span>
              <strong className="text-primary">{formatPaise(invoice.waived_paise)}</strong>
            </div>
            <div>
              <span className="text-muted-foreground block">Paid</span>
              <strong className="text-primary">{formatPaise(invoice.paid_paise)}</strong>
            </div>
            <div>
              <span className="text-muted-foreground block">Outstanding</span>
              <strong className="text-rose-700">{formatPaise(invoice.outstanding_paise)}</strong>
            </div>
          </div>

          {invoice.payments?.length > 0 && (
            <div className="space-y-1.5">
              <p className="font-bold text-foreground uppercase text-[11px]">Payments &amp; Receipts</p>
              {invoice.payments.map((p) => (
                <div key={p.id} className="flex items-center justify-between p-2.5 bg-primary/10 border border-primary/30 rounded-lg">
                  <span>
                    <strong>{p.receipt_number}</strong> • {p.method} • {formatPaise(p.amount_paise)}
                  </span>
                  {p.receipt_id && (
                    <button
                      type="button"
                      onClick={() => feesApi.downloadReceiptPdf(p.receipt_id, p.receipt_number)}
                      className="font-semibold text-primary hover:underline cursor-pointer"
                    >
                      Download PDF ↓
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}

          {isPayable && (canAccountantActions || canAdminActions) && (
            <div className="flex flex-wrap gap-2 pt-2 border-t border-border">
              {canAccountantActions && (
                <>
                  <Button type="button" onClick={() => setActionPanel('manual')}>Record Full Payment</Button>
                  <Button type="button" variant="secondary" onClick={() => setActionPanel('late_fee')}>+ Late Fee</Button>
                </>
              )}
              {canAdminActions && (
                <>
                  <Button type="button" variant="secondary" onClick={() => setActionPanel('concession')}>Apply Concession</Button>
                  <Button type="button" variant="secondary" onClick={() => setActionPanel('waiver')}>Apply Waiver</Button>
                  <Button type="button" variant="secondary" onClick={() => setActionPanel('cancel')}>Cancel Invoice</Button>
                </>
              )}
            </div>
          )}

          {actionPanel === 'manual' && (
            <div className="p-4 bg-primary/10/50 border border-primary/30 rounded-xl space-y-3">
              <p className="font-bold text-foreground">Record Manual Full Payment (No Partial Payments)</p>
              <p className="text-muted-foreground">
                Exact Outstanding Amount: <strong className="text-primary">{formatPaise(invoice.outstanding_paise)}</strong> (auto-derived; immutable).
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <AppSelect value={method} onChange={(e) => setMethod(e.target.value)} className="px-3 py-2 border border-border rounded-lg bg-background">
                  <option value="CASH">Cash</option>
                  <option value="CHEQUE">Cheque</option>
                  <option value="UPI_OFFLINE">UPI (Offline)</option>
                  <option value="BANK_TRANSFER">Bank Transfer</option>
                  <option value="DD">Demand Draft</option>
                </AppSelect>
                <input
                  type="text"
                  placeholder="Reference / Cheque / UTR No."
                  value={reference}
                  onChange={(e) => setReference(e.target.value)}
                  className="px-3 py-2 border border-border rounded-lg bg-background"
                />
              </div>
              <input
                type="text"
                placeholder="Note (optional)"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                className="w-full px-3 py-2 border border-border rounded-lg bg-background"
              />
              {!confirmManualOpen ? (
                <Button type="button" onClick={() => setConfirmManualOpen(true)}>
                  Review &amp; Confirm Payment
                </Button>
              ) : (
                <div className="p-3 bg-amber-50 border border-amber-300 rounded-lg space-y-2">
                  <p className="font-semibold text-amber-900">
                    Confirm irreversible receipt of {formatPaise(invoice.outstanding_paise)} via {method}? Payments cannot be reversed.
                  </p>
                  <div className="flex gap-2">
                    <Button type="button" onClick={() => manualPayMutation.mutate()} disabled={manualPayMutation.isPending}>
                      {manualPayMutation.isPending ? 'Recording...' : 'Yes, Record Immutable Payment'}
                    </Button>
                    <Button type="button" variant="secondary" onClick={() => setConfirmManualOpen(false)}>Back</Button>
                  </div>
                </div>
              )}
            </div>
          )}

          {actionPanel === 'late_fee' && (
            <div className="p-4 bg-muted/50 border border-border rounded-xl space-y-2">
              <input type="text" placeholder="Late Fee Amount (₹)" value={amountRupees} onChange={(e) => setAmountRupees(e.target.value)} className="w-full px-3 py-2 border border-border rounded-lg bg-background" />
              <input type="text" placeholder="Note" value={note} onChange={(e) => setNote(e.target.value)} className="w-full px-3 py-2 border border-border rounded-lg bg-background" />
              <Button type="button" onClick={() => lateFeeMutation.mutate()} disabled={lateFeeMutation.isPending}>Add Late Fee</Button>
            </div>
          )}

          {actionPanel === 'waiver' && (
            <div className="p-4 bg-muted/50 border border-border rounded-xl space-y-2">
              <input type="text" placeholder="Waiver Amount (₹)" value={amountRupees} onChange={(e) => setAmountRupees(e.target.value)} className="w-full px-3 py-2 border border-border rounded-lg bg-background" />
              <input type="text" placeholder="Reason (required)" value={reason} onChange={(e) => setReason(e.target.value)} className="w-full px-3 py-2 border border-border rounded-lg bg-background" />
              <Button type="button" onClick={() => waiverMutation.mutate()} disabled={waiverMutation.isPending}>Apply Waiver</Button>
            </div>
          )}

          {actionPanel === 'concession' && (
            <div className="p-4 bg-muted/50 border border-border rounded-xl space-y-2">
              <AppSelect value={concessionType} onChange={(e) => setConcessionType(e.target.value)} className="w-full px-3 py-2 border border-border rounded-lg bg-background">
                <option value="FIXED">Fixed Amount (₹)</option>
                <option value="PERCENTAGE">Percentage (%)</option>
                <option value="FULL_EXEMPTION">Full Exemption (100%)</option>
              </AppSelect>
              {concessionType !== 'FULL_EXEMPTION' && (
                <input type="text" placeholder={concessionType === 'FIXED' ? 'Amount (₹)' : 'Percent (e.g. 25)'} value={concessionValue} onChange={(e) => setConcessionValue(e.target.value)} className="w-full px-3 py-2 border border-border rounded-lg bg-background" />
              )}
              <input type="text" placeholder="Reason (required)" value={reason} onChange={(e) => setReason(e.target.value)} className="w-full px-3 py-2 border border-border rounded-lg bg-background" />
              <Button type="button" onClick={() => concessionMutation.mutate()} disabled={concessionMutation.isPending}>Apply Concession</Button>
            </div>
          )}

          {actionPanel === 'cancel' && (
            <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl space-y-2">
              <input type="text" placeholder="Cancellation Reason (required)" value={reason} onChange={(e) => setReason(e.target.value)} className="w-full px-3 py-2 border border-border rounded-lg bg-background" />
              <Button type="button" onClick={() => cancelMutation.mutate()} disabled={cancelMutation.isPending}>Confirm Invoice Cancellation</Button>
            </div>
          )}
        </div>
      )}
    </Modal>
  )
}
