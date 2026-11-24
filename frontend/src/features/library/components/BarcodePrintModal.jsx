import React from 'react'

export default function BarcodePrintModal({ isOpen, onClose, copy }) {
  if (!isOpen || !copy) return null

  const handlePrint = () => {
    window.print()
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-xl max-w-sm w-full p-6 shadow-xl border border-slate-200 space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-bold text-slate-900">Physical Copy Barcode Label</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 text-lg">&times;</button>
        </div>

        {/* Printable Label Card */}
        <div className="p-6 bg-white border-2 border-dashed border-slate-300 rounded-xl text-center space-y-3">
          <p className="text-2xs font-bold uppercase tracking-wider text-slate-400">School Library</p>
          <h4 className="font-bold text-slate-900 text-sm line-clamp-2">{copy.book_title}</h4>
          
          {/* Simulated Code128 Barcode Graphic */}
          <div className="flex justify-center items-end h-16 space-x-1 my-2 bg-slate-50 p-2 rounded-lg">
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

          <div className="flex justify-between items-center text-xs font-mono font-bold text-slate-800 px-2">
            <span>{copy.barcode}</span>
            <span className="text-indigo-600">{copy.accession_number}</span>
          </div>

          {copy.shelf_location && (
            <p className="text-3xs text-slate-500">Location: {copy.shelf_location}</p>
          )}
        </div>

        <div className="flex justify-end space-x-2 pt-2">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-xl text-xs font-semibold"
          >
            Close
          </button>
          <button
            onClick={handlePrint}
            className="px-5 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold shadow-xs flex items-center space-x-1"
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
