import { Alert as ShadcnAlert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { cn } from '@/lib/utils'

const TYPE_STYLES = {
  info: 'bg-muted/50 border-border text-foreground',
  success: 'bg-primary/10 border-primary/30 text-primary',
  warning: 'bg-amber-500/10 border-amber-500/30 text-amber-800 dark:text-amber-300',
  error: 'bg-destructive/10 border-destructive/30 text-destructive',
}

export function AppAlert({ children, type = 'info', title, className = '', ...props }) {
  return (
    <ShadcnAlert
      variant={type === 'error' ? 'destructive' : 'default'}
      className={cn('block', TYPE_STYLES[type] || TYPE_STYLES.info, className)}
      {...props}
    >
      {title && <AlertTitle className="font-semibold mb-1">{title}</AlertTitle>}
      <AlertDescription className="text-xs sm:text-sm text-current">{children}</AlertDescription>
    </ShadcnAlert>
  )
}

export { AppAlert as Alert }
export default AppAlert
