import React, { useState } from 'react'

import AppSelect from '@/components/ui/AppSelect'
export default function IssueReturnTab({
  onIssue,
  onReturn,
  onLookupBorrower,
  onLookupCopy,
}) {
  // Mode: 'issue' or 'return'
  const [mode, setMode] = useState('issue')

  // Issue State
  const [borrowerType, setBorrowerType] = useState('STUDENT')
  const [borrowerQuery, setBorrowerQuery] = useState('')
  const [borrowerResults, setBorrowerResults] = useState([])
  const [selectedBorrower, setSelectedBorrower] = useState(null)
  const [isSearchingBorrower, setIsSearchingBorrower] = useState(false)

  const [copyInput, setCopyInput] = useState('')
  const [foundCopy, setFoundCopy] = useState(null)
  const [isLookingUpCopy, setIsLookingUpCopy] = useState(false)
  const [copyError, setCopyError] = useState('')

  // Return State
  const [returnInput, setReturnInput] = useState('')
  const [returnFoundCopy, setReturnFoundCopy] = useState(null)
  const [returnCondition, setReturnCondition] = useState('GOOD')
  const [returnNotes, setReturnNotes] = useState('')
  const [isLookingUpReturn, setIsLookingUpReturn] = useState(false)
  const [returnError, setReturnError] = useState('')

  // Borrower search
  const handleSearchBorrower = async (e) => {
    e.preventDefault()
    if (!borrowerQuery.trim()) return
    setIsSearchingBorrower(true)
    setSelectedBorrower(null)
    try {
      const results = await onLookupBorrower({
        borrower_type: borrowerType,
        query: borrowerQuery.trim(),
      })
      setBorrowerResults(results)
      if (results.length === 1) {
        setSelectedBorrower(results[0])
      }
    } catch (err) {
      setBorrowerResults([])
    } finally {
      setIsSearchingBorrower(false)
    }
  }

  // Copy lookup for Issue
  const handleLookupCopyForIssue = async (e) => {
    e.preventDefault()
    if (!copyInput.trim()) return
    setIsLookingUpCopy(true)
    setCopyError('')
    setFoundCopy(null)
    try {
      const copy = await onLookupCopy(copyInput.trim())
      setFoundCopy(copy)
    } catch (err) {
      setCopyError(err.response?.data?.detail || 'Copy not found with that barcode or accession number.')
    } finally {
      setIsLookingUpCopy(false)
    }
  }

  // Execute Issue
  const handleConfirmIssue = async () => {
    if (!selectedBorrower || !foundCopy) return
    await onIssue({
      borrower_type: selectedBorrower.borrower_type,
      student_id: selectedBorrower.borrower_type === 'STUDENT' ? selectedBorrower.id : null,
      staff_id: selectedBorrower.borrower_type !== 'STUDENT' ? selectedBorrower.id : null,
      copy_id: foundCopy.id,
    })
    // Reset copy
    setCopyInput('')
    setFoundCopy(null)
  }

  // Copy lookup for Return
  const handleLookupCopyForReturn = async (e) => {
    e.preventDefault()
    if (!returnInput.trim()) return
    setIsLookingUpReturn(true)
    setReturnError('')
    setReturnFoundCopy(null)
    try {
      const copy = await onLookupCopy(returnInput.trim())
      setReturnFoundCopy(copy)
      if (copy.condition) setReturnCondition(copy.condition)
    } catch (err) {
      setReturnError(err.response?.data?.detail || 'Copy not found.')
    } finally {
      setIsLookingUpReturn(false)
    }
  }

  // Execute Return
  const handleConfirmReturn = async () => {
    if (!returnFoundCopy) return
    await onReturn({
      copy_id: returnFoundCopy.id,
      return_condition: returnCondition,
      return_notes: returnNotes,
    })
    setReturnInput('')
    setReturnFoundCopy(null)
    setReturnNotes('')
  }

  return (
    <div className="space-y-6">
      {/* Mode Switcher */}
      <div className="flex border-b border-border">
        <button
          onClick={() => setMode('issue')}
          className={`py-3 px-6 text-sm font-bold border-b-2 transition ${
            mode === 'issue'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Book Issue (Check-Out)
        </button>
        <button
          onClick={() => setMode('return')}
          className={`py-3 px-6 text-sm font-bold border-b-2 transition ${
            mode === 'return'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Book Return (Check-In)
        </button>
      </div>

      {mode === 'issue' ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Step 1: Select Borrower */}
          <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-foreground uppercase tracking-wider flex items-center">
                <span className="w-5 h-5 rounded-full bg-primary text-white text-2xs flex items-center justify-center font-bold mr-2">1</span>
                Select Borrower
              </h3>
              <div className="flex space-x-1 bg-muted p-0.5 rounded-xl">
                {[
                  { id: 'STUDENT', label: 'Student' },
                  { id: 'STAFF', label: 'Staff' },
                ].map(({ id, label }) => (
                  <button
                    key={id}
                    type="button"
                    onClick={() => {
                      setBorrowerType(id)
                      setSelectedBorrower(null)
                      setBorrowerResults([])
                    }}
                    className={`px-3 py-1 text-2xs font-bold rounded-lg transition cursor-pointer ${
                      borrowerType === id
                        ? 'bg-background text-primary shadow-2xs'
                        : 'text-muted-foreground hover:text-foreground'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            <form onSubmit={handleSearchBorrower} className="flex gap-2">
              <input
                type="text"
                placeholder={
                  borrowerType === 'STUDENT'
                    ? 'Enter student name or admission number...'
                    : 'Enter employee ID or staff name...'
                }
                value={borrowerQuery}
                onChange={(e) => setBorrowerQuery(e.target.value)}
                className="flex-1 px-3.5 py-2 bg-muted/50 border border-border rounded-xl text-sm focus:outline-hidden focus:ring-2 focus:ring-ring focus:bg-background"
              />
              <button
                type="submit"
                disabled={isSearchingBorrower}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-900 text-white rounded-xl text-xs font-semibold shadow-xs disabled:opacity-50"
              >
                {isSearchingBorrower ? 'Searching...' : 'Search'}
              </button>
            </form>

            {borrowerResults.length > 1 && !selectedBorrower && (
              <div className="max-h-48 overflow-y-auto space-y-2 divide-y divide-slate-100 border border-border rounded-xl p-2 bg-muted/50">
                {borrowerResults.map((b) => (
                  <div
                    key={b.id}
                    onClick={() => setSelectedBorrower(b)}
                    className="p-2.5 hover:bg-background rounded-lg cursor-pointer transition flex items-center justify-between text-xs"
                  >
                    <div>
                      <p className="font-bold text-foreground">{b.name}</p>
                      <p className="text-3xs text-muted-foreground font-mono">{b.identifier}</p>
                    </div>
                    <span className={`px-2 py-0.5 rounded-full text-3xs font-bold ${
                      b.eligibility.is_eligible ? 'bg-primary/10 text-primary' : 'bg-rose-50 text-rose-700'
                    }`}>
                      {b.eligibility.is_eligible ? 'Eligible' : 'Ineligible'}
                    </span>
                  </div>
                ))}
              </div>
            )}

            {selectedBorrower && (
              <div className={`p-4 rounded-xl border ${
                selectedBorrower.eligibility.is_eligible
                  ? 'bg-primary/10/50 border-primary/30'
                  : 'bg-rose-50/50 border-rose-200'
              }`}>
                <div className="flex justify-between items-start">
                  <div>
                    <h4 className="font-bold text-foreground text-sm">{selectedBorrower.name}</h4>
                    <p className="text-xs text-muted-foreground font-mono mt-0.5">{selectedBorrower.identifier} • {selectedBorrower.borrower_type}</p>
                  </div>
                  <button
                    onClick={() => setSelectedBorrower(null)}
                    className="text-2xs text-muted-foreground hover:text-muted-foreground underline"
                  >
                    Change
                  </button>
                </div>

                <div className="mt-3 pt-3 border-t border-border/50 flex items-center justify-between text-xs">
                  <span className="text-muted-foreground">Active Borrowed Books:</span>
                  <span className="font-bold text-foreground font-mono">
                    {selectedBorrower.eligibility.active_loans_count} / {selectedBorrower.eligibility.max_active_books}
                  </span>
                </div>

                {!selectedBorrower.eligibility.is_eligible && (
                  <div className="mt-2 text-2xs text-rose-700 font-medium">
                    ⚠️ {selectedBorrower.eligibility.reasons.join(', ')}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Step 2: Scan Physical Copy & Issue */}
          <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
            <h3 className="text-sm font-bold text-foreground uppercase tracking-wider flex items-center">
              <span className="w-5 h-5 rounded-full bg-primary text-white text-2xs flex items-center justify-center font-bold mr-2">2</span>
              Scan / Enter Book Barcode
            </h3>

            <form onSubmit={handleLookupCopyForIssue} className="flex gap-2">
              <input
                type="text"
                placeholder="Scan barcode or enter accession number (e.g. LIB-0001)..."
                value={copyInput}
                onChange={(e) => setCopyInput(e.target.value)}
                autoFocus
                className="flex-1 px-3.5 py-2 bg-muted/50 border border-border rounded-xl text-sm font-mono focus:outline-hidden focus:ring-2 focus:ring-ring focus:bg-background"
              />
              <button
                type="submit"
                disabled={isLookingUpCopy}
                className="px-4 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-semibold shadow-xs disabled:opacity-50"
              >
                {isLookingUpCopy ? 'Looking up...' : 'Find Copy'}
              </button>
            </form>

            {copyError && (
              <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs">
                {copyError}
              </div>
            )}

            {foundCopy && (
              <div className="p-4 bg-muted/50 rounded-xl border border-border space-y-3">
                <div className="flex justify-between items-start">
                  <div>
                    <h4 className="font-bold text-foreground text-sm">{foundCopy.book_title}</h4>
                    <p className="text-xs text-muted-foreground font-mono mt-0.5">
                      Accession: {foundCopy.accession_number} • Barcode: {foundCopy.barcode}
                    </p>
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-3xs font-bold ${
                    foundCopy.status === 'AVAILABLE' ? 'bg-primary/10 text-primary' : 'bg-amber-50 text-amber-700'
                  }`}>
                    {foundCopy.status}
                  </span>
                </div>

                <div className="text-xs text-muted-foreground flex justify-between">
                  <span>Shelf: {foundCopy.shelf_location || 'Not set'}</span>
                  <span>Condition: {foundCopy.condition}</span>
                </div>

                {foundCopy.status !== 'AVAILABLE' && (
                  <p className="text-2xs text-amber-700 font-medium">
                    ⚠️ This physical copy is currently marked as {foundCopy.status}. It cannot be issued.
                  </p>
                )}

                <button
                  type="button"
                  onClick={handleConfirmIssue}
                  disabled={!selectedBorrower?.eligibility?.is_eligible || foundCopy.status !== 'AVAILABLE'}
                  className="w-full mt-2 py-2.5 bg-primary hover:bg-primary/90 text-white font-bold rounded-xl text-xs shadow-xs transition disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  Confirm Issue & Check Out
                </button>
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Return Mode */
        <div className="max-w-2xl mx-auto bg-background border border-border rounded-xl p-6 shadow-xs space-y-5">
          <div>
            <h3 className="text-base font-bold text-foreground">Return Physical Book Copy</h3>
            <p className="text-xs text-muted-foreground mt-1">Scan the copy barcode or enter the accession number to process return.</p>
          </div>

          <form onSubmit={handleLookupCopyForReturn} className="flex gap-2">
            <input
              type="text"
              placeholder="Scan copy barcode or accession number (e.g. LIB-0001)..."
              value={returnInput}
              onChange={(e) => setReturnInput(e.target.value)}
              autoFocus
              className="flex-1 px-3.5 py-2.5 bg-muted/50 border border-border rounded-xl text-sm font-mono focus:outline-hidden focus:ring-2 focus:ring-ring focus:bg-background"
            />
            <button
              type="submit"
              disabled={isLookingUpReturn}
              className="px-5 py-2.5 bg-slate-800 hover:bg-slate-900 text-white rounded-xl text-xs font-semibold shadow-xs disabled:opacity-50"
            >
              {isLookingUpReturn ? 'Finding...' : 'Identify Copy'}
            </button>
          </form>

          {returnError && (
            <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs">
              {returnError}
            </div>
          )}

          {returnFoundCopy && (
            <div className="p-5 bg-muted/50 rounded-xl border border-border space-y-4">
              <div className="flex justify-between items-start">
                <div>
                  <h4 className="font-bold text-foreground text-sm">{returnFoundCopy.book_title}</h4>
                  <p className="text-xs text-muted-foreground font-mono mt-0.5">
                    Accession: {returnFoundCopy.accession_number} • Barcode: {returnFoundCopy.barcode}
                  </p>
                </div>
                <span className={`px-2 py-0.5 rounded-full text-3xs font-bold ${
                  returnFoundCopy.status === 'ISSUED' ? 'bg-amber-50 text-amber-700' : 'bg-muted text-muted-foreground'
                }`}>
                  Current Status: {returnFoundCopy.status}
                </span>
              </div>

              {returnFoundCopy.status !== 'ISSUED' ? (
                <div className="p-3 bg-amber-50 border border-amber-200 text-amber-800 rounded-xl text-xs">
                  ℹ️ This copy is not currently marked as Issued on an active loan (Status: {returnFoundCopy.status}).
                </div>
              ) : (
                <div className="space-y-3 pt-2">
                  <div>
                    <label className="block text-xs font-semibold text-foreground mb-1">
                      Return Condition Inspection
                    </label>
                    <AppSelect
                      value={returnCondition}
                      onChange={(e) => setReturnCondition(e.target.value)}
                      className="w-full px-3 py-2 bg-background border border-border rounded-xl text-xs font-medium"
                    >
                      <option value="EXCELLENT">Excellent</option>
                      <option value="GOOD">Good</option>
                      <option value="FAIR">Fair</option>
                      <option value="POOR">Poor</option>
                      <option value="DAMAGED">Damaged (Requires Maintenance / Incident)</option>
                    </AppSelect>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-foreground mb-1">
                      Return Notes (Optional)
                    </label>
                    <textarea
                      rows={2}
                      placeholder="Remarks on copy condition or return circumstances..."
                      value={returnNotes}
                      onChange={(e) => setReturnNotes(e.target.value)}
                      className="w-full px-3 py-2 bg-background border border-border rounded-xl text-xs focus:outline-hidden focus:ring-2 focus:ring-ring"
                    />
                  </div>

                  <button
                    type="button"
                    onClick={handleConfirmReturn}
                    className="w-full py-2.5 bg-primary hover:bg-emerald-700 text-white font-bold rounded-xl text-xs shadow-xs transition"
                  >
                    Confirm Return & Check In
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
