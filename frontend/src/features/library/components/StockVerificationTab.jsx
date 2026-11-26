import React, { useState } from 'react'

export default function StockVerificationTab({
  sessions = [],
  activeSession,
  onStartSession,
  onScanBarcode,
  onFinalizeSession,
  onSelectSession,
}) {
  const [newSessionName, setNewSessionName] = useState('')
  const [newSessionNotes, setNewSessionNotes] = useState('')
  const [isStarting, setIsStarting] = useState(false)

  const [barcodeInput, setBarcodeInput] = useState('')
  const [isScanning, setIsScanning] = useState(false)
  const [scanMessage, setScanMessage] = useState(null)

  const handleStart = async (e) => {
    e.preventDefault()
    if (!newSessionName.trim()) return
    setIsStarting(true)
    try {
      await onStartSession({
        session_name: newSessionName.trim(),
        notes: newSessionNotes.trim(),
      })
      setNewSessionName('')
      setNewSessionNotes('')
    } finally {
      setIsStarting(false)
    }
  }

  const handleScan = async (e) => {
    e.preventDefault()
    if (!barcodeInput.trim() || !activeSession) return
    setIsScanning(true)
    setScanMessage(null)
    try {
      const item = await onScanBarcode(activeSession.id, barcodeInput.trim())
      setScanMessage({
        type: item.result_status === 'MATCHED' ? 'success' : 'warning',
        text: `Barcode ${item.scanned_barcode}: ${item.result_status} ${item.book_title ? `(${item.book_title})` : ''}`,
      })
      setBarcodeInput('')
    } catch (err) {
      setScanMessage({ type: 'error', text: err.response?.data?.detail || 'Scan failed.' })
    } finally {
      setIsScanning(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Active Session Or Start New Session */}
      {!activeSession ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Start Audit Form */}
          <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
            <h3 className="text-sm font-bold text-foreground uppercase tracking-wider flex items-center">
              <svg className="w-5 h-5 mr-2 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
              </svg>
              Start Verification Session
            </h3>
            <p className="text-xs text-muted-foreground">
              Audit the physical collection by scanning shelf copies and comparing them against system inventory records.
            </p>

            <form onSubmit={handleStart} className="space-y-3 pt-2">
              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">Session Name / Audit Code</label>
                <input
                  type="text"
                  placeholder="e.g. Annual Audit Term 1 - 2026"
                  value={newSessionName}
                  onChange={(e) => setNewSessionName(e.target.value)}
                  className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs focus:outline-hidden focus:ring-2 focus:ring-ring"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-foreground mb-1">Notes (Optional)</label>
                <textarea
                  rows={2}
                  placeholder="Audit scope, shelves being checked..."
                  value={newSessionNotes}
                  onChange={(e) => setNewSessionNotes(e.target.value)}
                  className="w-full px-3 py-2 bg-muted/50 border border-border rounded-xl text-xs focus:outline-hidden focus:ring-2 focus:ring-ring"
                />
              </div>

              <button
                type="submit"
                disabled={isStarting}
                className="w-full py-2.5 bg-primary hover:bg-primary/90 text-white font-bold rounded-xl text-xs shadow-xs transition disabled:opacity-50"
              >
                {isStarting ? 'Starting...' : 'Start Audit Session'}
              </button>
            </form>
          </div>

          {/* Past Audit Sessions */}
          <div className="lg:col-span-2 bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
            <h3 className="text-base font-bold text-foreground">Stock Verification Audit History</h3>
            {sessions.length === 0 ? (
              <p className="text-xs text-muted-foreground py-6 text-center">No past stock verification sessions recorded.</p>
            ) : (
              <div className="space-y-3">
                {sessions.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => onSelectSession(s.id)}
                    className="p-4 bg-muted/50 hover:bg-primary/10/50 rounded-xl border border-border cursor-pointer transition flex items-center justify-between"
                  >
                    <div>
                      <div className="font-bold text-foreground text-sm">{s.session_name}</div>
                      <div className="text-xs text-muted-foreground mt-1">
                        Started: {new Date(s.started_at).toLocaleDateString()} by {s.created_by_username || 'Staff'}
                      </div>
                    </div>
                    <div className="text-right">
                      <span className={`px-2.5 py-0.5 rounded-full text-3xs font-bold ${
                        s.status === 'IN_PROGRESS' ? 'bg-amber-50 text-amber-700 animate-pulse' : 'bg-primary/10 text-primary'
                      }`}>
                        {s.status}
                      </span>
                      <p className="text-3xs text-muted-foreground mt-1">{s.scanned_items_count || 0} scans</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Active Session Workspace */
        <div className="space-y-6">
          <div className="bg-background border border-border rounded-xl p-6 shadow-xs flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
            <div>
              <div className="flex items-center space-x-2">
                <span className="px-2 py-0.5 rounded-full text-3xs font-bold bg-amber-50 text-amber-700 uppercase">
                  {activeSession.status}
                </span>
                <span className="text-xs text-muted-foreground font-mono">ID: {activeSession.id.slice(0, 8)}</span>
              </div>
              <h2 className="text-xl font-bold text-foreground mt-1">{activeSession.session_name}</h2>
              <p className="text-xs text-muted-foreground mt-0.5">
                Started {new Date(activeSession.started_at).toLocaleString()} by {activeSession.created_by_username || 'Staff'}
              </p>
            </div>

            <div className="flex items-center space-x-3">
              <button
                onClick={() => onSelectSession(null)}
                className="px-3 py-2 bg-muted hover:bg-muted text-foreground rounded-xl text-xs font-semibold transition"
              >
                &larr; Back to Sessions
              </button>
              {activeSession.status === 'IN_PROGRESS' && (
                <button
                  onClick={() => onFinalizeSession(activeSession.id)}
                  className="px-4 py-2 bg-primary hover:bg-emerald-700 text-white rounded-xl text-xs font-bold shadow-xs transition"
                >
                  Finalize Audit Session
                </button>
              )}
            </div>
          </div>

          {/* Scanner Barcode Entry (When in progress) */}
          {activeSession.status === 'IN_PROGRESS' && (
            <div className="bg-primary/10/50 border border-primary/30 rounded-xl p-6 space-y-3">
              <h4 className="text-xs font-bold text-primary uppercase tracking-wider flex items-center">
                <span className="w-2.5 h-2.5 bg-primary rounded-full inline-block mr-2 animate-ping"></span>
                Barcode Scanner Active Entry
              </h4>
              <p className="text-xs text-primary">Scan barcodes in succession. Each physical book will be verified against inventory.</p>

              <form onSubmit={handleScan} className="flex gap-2 pt-1">
                <input
                  type="text"
                  placeholder="Scan copy barcode..."
                  value={barcodeInput}
                  onChange={(e) => setBarcodeInput(e.target.value)}
                  autoFocus
                  className="flex-1 px-4 py-2.5 bg-background border border-primary/30 rounded-xl text-sm font-mono focus:outline-hidden focus:ring-2 focus:ring-ring shadow-2xs"
                />
                <button
                  type="submit"
                  disabled={isScanning}
                  className="px-6 py-2.5 bg-primary hover:bg-primary/90 text-white font-bold rounded-xl text-xs shadow-xs disabled:opacity-50"
                >
                  {isScanning ? 'Verifying...' : 'Record Scan'}
                </button>
              </form>

              {scanMessage && (
                <div className={`p-3 rounded-xl text-xs font-medium ${
                  scanMessage.type === 'success' ? 'bg-primary/15 text-primary' :
                  scanMessage.type === 'warning' ? 'bg-amber-100 text-amber-800' :
                  'bg-rose-100 text-rose-800'
                }`}>
                  {scanMessage.text}
                </div>
              )}
            </div>
          )}

          {/* Verification Items Table */}
          <div className="bg-background border border-border rounded-xl shadow-xs overflow-hidden">
            <div className="p-4 bg-muted/50 border-b border-border flex justify-between items-center text-xs">
              <span className="font-bold text-foreground">Audit Scanned Items ({activeSession.items?.length || 0})</span>
              <div className="flex gap-2">
                {Object.entries(activeSession.discrepancy_counts || {}).map(([key, count]) => (
                  <span key={key} className="px-2 py-0.5 rounded-full text-3xs font-bold bg-background border border-border text-foreground">
                    {key}: {count}
                  </span>
                ))}
              </div>
            </div>

            <div className="max-h-96 overflow-y-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/50 text-muted-foreground uppercase tracking-wider font-semibold border-b border-border sticky top-0">
                  <tr>
                    <th className="py-2.5 px-4">Time</th>
                    <th className="py-2.5 px-4">Barcode</th>
                    <th className="py-2.5 px-4">Accession</th>
                    <th className="py-2.5 px-4">Book Title</th>
                    <th className="py-2.5 px-4">Audit Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-foreground">
                  {(!activeSession.items || activeSession.items.length === 0) ? (
                    <tr>
                      <td colSpan="5" className="py-8 text-center text-muted-foreground">
                        No barcodes scanned in this audit session yet.
                      </td>
                    </tr>
                  ) : (
                    activeSession.items.map((item) => {
                      let badge = 'bg-muted text-foreground'
                      if (item.result_status === 'MATCHED') badge = 'bg-primary/10 text-primary font-bold'
                      else if (item.result_status === 'MISSING') badge = 'bg-destructive/10 text-destructive font-bold'
                      else if (item.result_status === 'DUPLICATE') badge = 'bg-amber-50 text-amber-700 font-bold'
                      else if (item.result_status === 'UNEXPECTED') badge = 'bg-purple-50 text-purple-700 font-bold'

                      return (
                        <tr key={item.id} className="hover:bg-muted/50">
                          <td className="py-2 px-4 text-muted-foreground text-3xs">{new Date(item.scan_time).toLocaleTimeString()}</td>
                          <td className="py-2 px-4 font-mono font-medium">{item.scanned_barcode}</td>
                          <td className="py-2 px-4 font-mono text-muted-foreground">{item.accession_number || '—'}</td>
                          <td className="py-2 px-4 font-medium text-foreground max-w-xs truncate">{item.book_title || '—'}</td>
                          <td className="py-2 px-4">
                            <span className={`px-2 py-0.5 rounded-full text-3xs uppercase ${badge}`}>
                              {item.result_status}
                            </span>
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
