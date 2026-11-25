export function formatPaise(paise) {
  const amt = Number(paise || 0)
  const sign = amt < 0 ? '-' : ''
  const abs = Math.abs(amt)
  const rupees = Math.floor(abs / 100)
  const rem = String(abs % 100).padStart(2, '0')
  return `${sign}₹${rupees.toLocaleString('en-IN')}.${rem}`
}

export function rupeesInputToPaise(val) {
  const cleaned = String(val || '').trim()
  if (!cleaned) return 0
  if (!/^\d+(\.\d{1,2})?$/.test(cleaned)) return NaN
  const [r, p = ''] = cleaned.split('.')
  return parseInt(r, 10) * 100 + parseInt(p.padEnd(2, '0'), 10)
}
