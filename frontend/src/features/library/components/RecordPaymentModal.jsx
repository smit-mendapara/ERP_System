import React, { useState } from 'react'

export default function RecordPaymentModal({ isOpen, onClose, onSubmit, fine }) {
  const [amount, setAmount] = useState('')
  const [paymentMethod, setPaymentMethod] = useState('CASH')
  const [referenceNumber, setReferenceNumber] = useState('')
  const [notes, setNotes] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (!isOpen || !fine) return null

  const balance = parseFloat(fine.balance_amount)

  const handleSubmit = async (e) => {
    e.preventDefault()
    const payAmount = parseFloat(amount)
    if (!payAmount || payAmount <= 0) {
      setError('Please enter a valid positive payment amount.')
      return
    }
    if (payAmount > balance) {
      setError(`Payment cannot exceed outstanding balance of ₹${balance}.`)
      return
    }

    setIsSubmitting(true)
    setError('')
    try {
      await onSubmit({
        fine_id: fine.id,
        amount: payAmount,
        payment_method: paymentMethod,
        reference_number: referenceNumber,
        notes,
      })
      onClose()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to record fine payment.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl border border-slate-200 space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-bold text-slate-900">Record Fine Payment</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 text-lg">&times;</button>
        </div>

        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs">
            {error}
          </div>
        )}

        <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs space-y-1">
          <p className="font-semibold text-slate-800">{fine.book_title}</p>
          <p className="text-slate-500">Borrower: {fine.borrower_name} ({fine.borrower_identifier})</p>
          <div className="pt-2 flex justify-between font-bold border-t border-slate-200">
            <span className="text-slate-600">Outstanding Balance:</span>
            <span className="text-red-600 font-mono text-sm">₹{fine.balance_amount}</span>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <div className="flex justify-between items-center mb-1">
              <label className="text-2xs font-bold text-slate-700 uppercase">Payment Amount (₹) *</label>
              <button
                type="button"
                onClick={() => setAmount(balance.toFixed(2))}
                className="text-3xs text-indigo-600 font-bold hover:underline"
              >
                Pay Full Balance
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
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono font-bold text-slate-900"
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-2xs font-bold text-slate-700 uppercase mb-1">Payment Method</label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
              >
                <option value="CASH">Cash</option>
                <option value="CARD">Card / POS</option>
                <option value="UPI">UPI / Digital</option>
                <option value="BANK_TRANSFER">Bank Transfer</option>
              </select>
            </div>
            <div>
              <label className="block text-2xs font-bold text-slate-700 uppercase mb-1">Receipt / Ref No</label>
              <input
                type="text"
                placeholder="Optional ref..."
                value={referenceNumber}
                onChange={(e) => setReferenceNumber(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-2xs font-bold text-slate-700 uppercase mb-1">Notes</label>
            <input
              type="text"
              placeholder="Payment remarks..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-xl text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold shadow-xs disabled:opacity-50"
            >
              {isSubmitting ? 'Recording...' : 'Record Payment'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
