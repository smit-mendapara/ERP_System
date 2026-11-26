import { Badge as ShadcnBadge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

const VARIANT_MAP = {
  default: 'secondary',
  neutral: 'secondary',
  primary: 'default',
  danger: 'destructive',
  destructive: 'destructive',
  secondary: 'secondary',
  outline: 'outline',
  ghost: 'ghost',
  success: 'outline',
  warning: 'outline',
}

const EXTRA_CLASSES = {
  success: 'border-primary/30 bg-primary/10 text-primary',
  warning: 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-400',
}

export function AppBadge({ children, variant = 'default', className = '', ...props }) {
  const mappedVariant = VARIANT_MAP[variant] || 'secondary'

  return (
    <ShadcnBadge
      variant={mappedVariant}
      className={cn(EXTRA_CLASSES[variant], className)}
      {...props}
    >
      {children}
    </ShadcnBadge>
  )
}

export { AppBadge as Badge }
export default AppBadge
