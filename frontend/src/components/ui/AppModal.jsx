import * as React from 'react'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { cn } from '@/lib/utils'

const SIZE_MAP = {
  sm: 'max-w-sm',
  md: 'max-w-md',
  lg: 'max-w-lg',
  xl: 'max-w-xl',
  '2xl': 'max-w-2xl',
  '3xl': 'max-w-3xl',
  '4xl': 'max-w-4xl',
  '5xl': 'max-w-5xl',
  full: 'max-w-5xl',
}

export function AppModal({
  isOpen,
  onClose,
  title,
  children,
  maxWidth,
  size,
  className = '',
}) {
  const resolvedWidth = React.useMemo(() => {
    if (maxWidth) {
      return maxWidth
    }
    if (size && SIZE_MAP[size]) {
      return SIZE_MAP[size]
    }
    return 'max-w-lg'
  }, [maxWidth, size])

  return (
    <Dialog
      open={Boolean(isOpen)}
      onOpenChange={(open) => {
        if (!open) onClose?.()
      }}
    >
      <DialogContent
        className={cn(
          'w-[calc(100%-2rem)] max-h-[90vh] overflow-y-auto rounded-xl p-0 gap-0 border border-border shadow-2xl',
          resolvedWidth,
          className
        )}
      >
        {title && (
          <DialogHeader className="border-b border-border px-6 py-4">
            <DialogTitle className="text-lg font-semibold text-foreground">{title}</DialogTitle>
          </DialogHeader>
        )}
        <div className="px-6 py-4">{children}</div>
      </DialogContent>
    </Dialog>
  )
}

export { AppModal as Modal }
export default AppModal

