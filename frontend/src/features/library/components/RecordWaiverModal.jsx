import React, { useState } from 'react'

export default function RecordWaiverModal({ isOpen, onClose, onSubmit, fine }) {
  const [amount, setAmount] = useState('')
  const [reason, setReason] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (!isOpen || !fine) return null

  const balance = parseFloat(fine.balance_amount)

  const handleSubmit = async (e) => {
    e.preventDefault()
    const waiveAmount = parseFloat(amount)
    if (!waiveAmount || waiveAmount <= 0) {
      setError('Please enter a valid positive waiver amount.')
      return
    }
    if (waiveAmount > balance) {
      setError(`Waiver cannot exceed outstanding balance of ₹${balance}.`)
      return
    }
    if (!reason.trim() || reason.trim().length < 3) {
      setError('A mandatory justification reason must be provided.')
      return
    }

    setIsSubmitting(true)
    setError('')
    try {
      await onSubmit({
        fine_id: fine.id,
        amount: waiveAmount,
        reason: reason.trim(),
      })
      onClose()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to record fine waiver.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-xl max-w-md w-full p-6 shadow-xl border border-border space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-bold text-foreground">Authorize Fine Waiver / Reduction</h3>
          <button onClick={onClose} className="text-muted-foreground hover:text-muted-foreground text-lg">&times;</button>
        </div>

        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs">
            {error}
          </div>
        )}

        <div className="p-3 bg-purple-50/50 border border-purple-100 rounded-xl text-xs space-y-1">
          <p className="font-semibold text-foreground">{fine.book_title}</p>
          <p className="text-muted-foreground">Borrower: {fine.borrower_name} ({fine.borrower_identifier})</p>
          <div className="pt-2 flex justify-between font-bold border-t border-purple-200/60">
            <span className="text-muted-foreground">Current Balance:</span>
            <span className="text-purple-700 font-mono text-sm">₹{fine.balance_amount}</span>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <div className="flex justify-between items-center mb-1">
              <label className="text-2xs font-bold text-foreground uppercase">Waiver Amount (₹) *</label>
              <button
                type="button"
                onClick={() => setAmount(balance.toFixed(2))}
                className="text-3xs text-purple-600 font-bold hover:underline"
              >
                Waive Entire Balance
              </button>
            </div>
            <input
              type="number"
              step="0.01"
              max={balance}
              min="0.01"
              placeholder={`Up to ₹${balance.toFixed(2)}`}
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs font-mono font-bold text-foreground"
              required
            />
          </div>

          <div>
            <label className="block text-2xs font-bold text-foreground uppercase mb-1">
              Mandatory Justification Reason *
            </label>
            <textarea
              rows={3}
              placeholder="e.g. Student was hospitalized; approved medical exemption by Principal..."
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs focus:outline-hidden focus:ring-2 focus:ring-purple-500"
              required
            />
            <p className="text-3xs text-muted-foreground mt-0.5">This reason will be immutably recorded in the Activity Log audit trail.</p>
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 bg-muted hover:bg-muted text-foreground rounded-xl text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="px-5 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-xl text-xs font-bold shadow-xs disabled:opacity-50"
            >
              {isSubmitting ? 'Recording...' : 'Authorize Waiver'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
