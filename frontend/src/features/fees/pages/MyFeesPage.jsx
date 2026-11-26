import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useChild } from '../../auth/context/ChildContext'
import feesApi from '../api/feesApi'
import { formatPaise } from '../utils/money'
import Badge from '@/components/ui/AppBadge'
import Button from '@/components/ui/AppButton'
import Modal from '@/components/ui/AppModal'

import AppSelect from '@/components/ui/AppSelect'
export default function MyFeesPage() {
  const queryClient = useQueryClient()
  const { portalChildren, selectedChildId, setSelectedChildId } = useChild()
  const [selectedInvoice, setSelectedInvoice] = useState(null)
  const [gatewayOrder, setGatewayOrder] = useState(null)
  const [feedback, setFeedback] = useState('')

  const { data: invoices = [], isLoading } = useQuery({
    queryKey: ['portal-fees', selectedChildId],
    queryFn: () => feesApi.getPortalFees({ child_id: selectedChildId || undefined }),
  })

  const { data: invoiceDetail } = useQuery({
    queryKey: ['portal-fee-detail', selectedInvoice?.id],
    queryFn: () => feesApi.getPortalFeeDetail(selectedInvoice.id),
    enabled: Boolean(selectedInvoice?.id),
  })

  const payOnlineMutation = useMutation({
    mutationFn: (invoiceId) => feesApi.payOnline(invoiceId),
    onSuccess: (res) => {
      setGatewayOrder(res)
      setFeedback('')
    },
    onError: (err) => setFeedback(err.response?.data?.detail || 'Failed to initiate payment.'),
  })

  const simulateOutcomeMutation = useMutation({
    mutationFn: ({ orderId, outcome }) =>
      feesApi.mockGatewayCallback({ provider_order_id: orderId, outcome }),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['portal-fees'] })
      queryClient.invalidateQueries({ queryKey: ['portal-fee-detail'] })
      setGatewayOrder(null)
      setSelectedInvoice(null)
      setFeedback(
        res.status === 'SUCCESS'
          ? `Payment successful! Receipt ${res.receipt_number} issued.`
          : 'Simulated payment failed. Invoice remains payable.'
      )
    },
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">My Fees &amp; Receipts</h1>
          <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
            View school fee invoices, pay full balances online, and download official receipts.
          </p>
        </div>

        {portalChildren.length > 1 && (
          <AppSelect
            value={selectedChildId}
            onChange={(e) => setSelectedChildId(e.target.value)}
            className="px-3 py-2 text-xs font-semibold border border-border rounded-xl bg-background"
          >
            {portalChildren.map((c) => (
              <option key={c.id} value={c.id}>{c.full_name} ({c.admission_number})</option>
            ))}
          </AppSelect>
        )}
      </div>

      {feedback && (
        <div className="p-3 bg-primary/10 border border-primary/30 rounded-xl text-xs font-semibold text-primary">
          {feedback}
        </div>
      )}

      {isLoading ? (
        <div className="p-12 text-center text-xs text-muted-foreground bg-background rounded-2xl border border-border">
          Loading fee ledger...
        </div>
      ) : invoices.length === 0 ? (
        <div className="p-12 text-center text-xs text-muted-foreground bg-background rounded-2xl border border-border">
          No fee invoices found for this student.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {invoices.map((inv) => {
            const isPayable = ['UNPAID', 'OVERDUE'].includes(inv.effective_status)
            return (
              <div key={inv.id} className="bg-background p-5 rounded-2xl border border-border shadow-xs space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-bold text-sm text-foreground">
                      {inv.student_name} — Instalment #{inv.instalment_sequence}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {inv.class_name} • {inv.academic_year_name} • Due {inv.due_date}
                    </p>
                  </div>
                  <Badge variant={inv.effective_status === 'FULLY_PAID' ? 'success' : inv.effective_status === 'OVERDUE' ? 'danger' : 'warning'}>
                    {inv.effective_status}
                  </Badge>
                </div>

                <div className="flex items-center justify-between text-xs bg-muted/50 p-3 rounded-xl border border-border">
                  <div>
                    <span className="text-muted-foreground block">Total</span>
                    <strong className="text-foreground">{formatPaise(inv.total_paise)}</strong>
                  </div>
                  <div>
                    <span className="text-muted-foreground block">Outstanding</span>
                    <strong className="text-rose-700">{formatPaise(inv.outstanding_paise)}</strong>
                  </div>
                </div>

                <div className="flex items-center justify-between pt-1">
                  <button
                    type="button"
                    onClick={() => setSelectedInvoice(inv)}
                    className="text-xs font-semibold text-primary hover:underline cursor-pointer"
                  >
                    View Breakdown &amp; Receipts
                  </button>
                  {isPayable && (
                    <Button
                      type="button"
                      onClick={() => payOnlineMutation.mutate(inv.id)}
                      disabled={payOnlineMutation.isPending}
                      className="text-xs py-1.5 px-3"
                    >
                      Pay Online ({formatPaise(inv.outstanding_paise)})
                    </Button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Invoice Breakdown Modal */}
      {selectedInvoice && (
        <Modal isOpen={Boolean(selectedInvoice)} onClose={() => setSelectedInvoice(null)} title="Invoice Breakdown" size="md">
          {invoiceDetail ? (
            <div className="space-y-4 text-xs">
              <table className="w-full border border-border rounded-lg overflow-hidden">
                <thead className="bg-muted/50 border-b border-border text-[11px] uppercase text-muted-foreground">
                  <tr>
                    <th className="py-2 px-3 text-left">Fee Head</th>
                    <th className="py-2 px-3 text-right">Net</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {invoiceDetail.lines?.map((l) => (
                    <tr key={l.id}>
                      <td className="py-2 px-3">{l.fee_head_name}</td>
                      <td className="py-2 px-3 text-right font-semibold">{formatPaise(l.net_paise)}</td>
                    </tr>
                  ))}
                  {invoiceDetail.late_fee_paise > 0 && (
                    <tr>
                      <td className="py-2 px-3 text-amber-700">Late Fee</td>
                      <td className="py-2 px-3 text-right font-semibold">{formatPaise(invoiceDetail.late_fee_paise)}</td>
                    </tr>
                  )}
                  {invoiceDetail.concession_paise > 0 && (
                    <tr>
                      <td className="py-2 px-3 text-primary">Concession</td>
                      <td className="py-2 px-3 text-right font-semibold text-primary">-{formatPaise(invoiceDetail.concession_paise)}</td>
                    </tr>
                  )}
                </tbody>
              </table>

              {invoiceDetail.payments?.map((p) => (
                <div key={p.id} className="flex items-center justify-between p-2.5 bg-primary/10 border border-primary/30 rounded-lg">
                  <span>Receipt <strong>{p.receipt_number}</strong> • {formatPaise(p.amount_paise)}</span>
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
          ) : (
            <div className="p-6 text-center text-xs text-muted-foreground">Loading...</div>
          )}
        </Modal>
      )}

      {/* Simulated Payment Gateway Modal */}
      {gatewayOrder && (
        <Modal isOpen={Boolean(gatewayOrder)} onClose={() => setGatewayOrder(null)} title="Simulated Payment Gateway" size="md">
          <div className="space-y-4 text-xs">
            <div className="p-3 bg-amber-50 border border-amber-300 rounded-xl text-amber-900 font-semibold text-center">
              Simulated Payment Gateway — Demo Only. No real money is charged.
            </div>
            <div className="bg-muted/50 p-3.5 rounded-xl border border-border space-y-1">
              <div><strong>Order ID:</strong> <span className="font-mono">{gatewayOrder.provider_order_id}</span></div>
              <div><strong>Payable Amount:</strong> <strong className="text-primary">{formatPaise(gatewayOrder.amount_paise)}</strong></div>
            </div>
            <div className="flex gap-3">
              <Button
                type="button"
                onClick={() =>
                  simulateOutcomeMutation.mutate({ orderId: gatewayOrder.provider_order_id, outcome: 'success' })
                }
                disabled={simulateOutcomeMutation.isPending}
                className="flex-1"
              >
                Simulate Success
              </Button>
              <Button
                type="button"
                variant="secondary"
                onClick={() =>
                  simulateOutcomeMutation.mutate({ orderId: gatewayOrder.provider_order_id, outcome: 'failure' })
                }
                disabled={simulateOutcomeMutation.isPending}
                className="flex-1 text-rose-700 border-rose-200 hover:bg-rose-50"
              >
                Simulate Failure
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}
