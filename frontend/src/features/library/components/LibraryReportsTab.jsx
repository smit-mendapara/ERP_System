import React, { useState } from 'react'
import libraryApi from '../api/libraryApi'

export default function LibraryReportsTab() {
  const [reportType, setReportType] = useState('catalogue')

  const reportOptions = [
    { id: 'catalogue', label: '1. Book Catalogue Report' },
    { id: 'inventory', label: '2. Physical Copy Inventory Report' },
    { id: 'issued_books', label: '3. Currently Issued Books Report' },
    { id: 'overdue_books', label: '4. Overdue Books Report' },
    { id: 'reservations', label: '5. Reservation Queue & History Report' },
    { id: 'fines', label: '6. Fine Ledger & Outstanding Fines Report' },
    { id: 'lost_damaged', label: '7. Lost & Damaged Copies Incident Report' },
    { id: 'acquisitions', label: '8. Book Acquisition History Report' },
  ]

  const handleExportCsv = () => {
    libraryApi.exportReportCsv(reportType)
  }

  return (
    <div className="space-y-6">
      <div className="bg-background border border-border rounded-xl p-6 shadow-xs space-y-4">
        <div>
          <h3 className="text-base font-bold text-foreground">Library Reports & CSV Exports</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Generate and export comprehensive circulation, inventory, financial, and audit data in CSV format.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 pt-2">
          {reportOptions.map((opt) => (
            <button
              key={opt.id}
              onClick={() => setReportType(opt.id)}
              className={`p-3 rounded-xl border text-left transition ${
                reportType === opt.id
                  ? 'border-primary bg-primary/10/50 shadow-2xs'
                  : 'border-border bg-muted/50 hover:bg-muted/50'
              }`}
            >
              <div className={`text-xs font-bold ${reportType === opt.id ? 'text-primary' : 'text-foreground'}`}>
                {opt.label}
              </div>
              <p className="text-3xs text-muted-foreground mt-1">Exportable data spreadsheet</p>
            </button>
          ))}
        </div>

        <div className="pt-4 border-t border-border flex items-center justify-between">
          <span className="text-xs text-muted-foreground font-medium">
            Selected: <strong className="text-primary">{reportOptions.find((r) => r.id === reportType)?.label}</strong>
          </span>
          <button
            onClick={handleExportCsv}
            className="px-5 py-2.5 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-bold shadow-xs flex items-center space-x-2 transition"
          >
            <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            <span>Download CSV Spreadsheet</span>
          </button>
        </div>
      </div>
    </div>
  )
}
