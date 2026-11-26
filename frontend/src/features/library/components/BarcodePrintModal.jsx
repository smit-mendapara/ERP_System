import React from 'react'

export default function BarcodePrintModal({ isOpen, onClose, copy }) {
  if (!isOpen || !copy) return null

  const handlePrint = () => {
    window.print()
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-background rounded-xl max-w-sm w-full p-6 shadow-xl border border-border space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-bold text-foreground">Physical Copy Barcode Label</h3>
          <button onClick={onClose} className="text-muted-foreground hover:text-muted-foreground text-lg">&times;</button>
        </div>

        {/* Printable Label Card */}
        <div className="p-6 bg-background border-2 border-dashed border-border rounded-xl text-center space-y-3">
          <p className="text-2xs font-bold uppercase tracking-wider text-muted-foreground">School Library</p>
          <h4 className="font-bold text-foreground text-sm line-clamp-2">{copy.book_title}</h4>
          
          {/* Simulated Code128 Barcode Graphic */}
          <div className="flex justify-center items-end h-16 space-x-1 my-2 bg-muted/50 p-2 rounded-lg">
            {copy.barcode.split('').map((char, idx) => {
              const code = char.charCodeAt(0)
              const height = 30 + (code % 30)
              const width = (code % 2 === 0) ? 'w-1' : 'w-1.5'
              return (
                <div
                  key={idx}
                  className={`bg-slate-900 ${width} rounded-2xs`}
                  style={{ height: `${height}px` }}
                />
              )
            })}
          </div>

          <div className="flex justify-between items-center text-xs font-mono font-bold text-foreground px-2">
            <span>{copy.barcode}</span>
            <span className="text-primary">{copy.accession_number}</span>
          </div>

          {copy.shelf_location && (
            <p className="text-3xs text-muted-foreground">Location: {copy.shelf_location}</p>
          )}
        </div>

        <div className="flex justify-end space-x-2 pt-2">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-muted hover:bg-muted text-foreground rounded-xl text-xs font-semibold"
          >
            Close
          </button>
          <button
            onClick={handlePrint}
            className="px-5 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-bold shadow-xs flex items-center space-x-1"
          >
            <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
            </svg>
            <span>Print Label</span>
          </button>
        </div>
      </div>
    </div>
  )
}
