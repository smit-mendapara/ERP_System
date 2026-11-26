import { Loader2 } from 'lucide-react'
import { Button as ShadcnButton } from '@/components/ui/button'
import { cn } from '@/lib/utils'

const VARIANT_MAP = {
  primary: 'default',
  secondary: 'outline',
  danger: 'destructive',
  ghost: 'ghost',
  success: 'default',
  default: 'default',
  outline: 'outline',
  destructive: 'destructive',
  link: 'link',
}

const SIZE_MAP = {
  sm: 'sm',
  md: 'default',
  lg: 'lg',
  default: 'default',
  xs: 'xs',
}

export function AppButton({
  children,
  variant = 'primary',
  size = 'md',
  type = 'button',
  disabled = false,
  loading = false,
  onClick,
  className = '',
  ...props
}) {
  const mappedVariant = VARIANT_MAP[variant] || 'default'
  const mappedSize = SIZE_MAP[size] || 'default'

  return (
    <ShadcnButton
      type={type}
      variant={mappedVariant}
      size={mappedSize}
      disabled={disabled || loading}
      onClick={onClick}
      className={cn(
        variant === 'success' && 'bg-primary text-primary-foreground hover:bg-primary/90',
        className
      )}
      {...props}
    >
      {loading && <Loader2 className="animate-spin" />}
      {children}
    </ShadcnButton>
  )
}

export { AppButton as Button }
export default AppButton
