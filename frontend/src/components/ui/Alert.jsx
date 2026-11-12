import React from 'react'

export function Alert({ children, type = 'info', title, className = '' }) {
  const styles = {
    info: 'bg-blue-50 border-blue-200 text-blue-800',
    success: 'bg-emerald-50 border-emerald-200 text-emerald-800',
    warning: 'bg-amber-50 border-amber-200 text-amber-800',
    error: 'bg-rose-50 border-rose-200 text-rose-800',
  }

  return (
    <div className={`p-4 rounded-lg border text-sm ${styles[type] || styles.info} ${className}`} role="alert">
      {title && <h5 className="font-semibold mb-1">{title}</h5>}
      <div className="text-xs sm:text-sm">{children}</div>
    </div>
  )
}

export default Alert

