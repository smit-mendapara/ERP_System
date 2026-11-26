import { Input as ShadcnInput } from '@/components/ui/input'
import { cn } from '@/lib/utils'

export function AppInput({
  label,
  id,
  name,
  type = 'text',
  error,
  helperText,
  className = '',
  required = false,
  ...props
}) {
  const inputId = id || name

  return (
    <div className="w-full">
      {label && (
        <label htmlFor={inputId} className="block text-sm font-medium text-foreground mb-1">
          {label} {required && <span className="text-destructive">*</span>}
        </label>
      )}
      <ShadcnInput
        id={inputId}
        name={name}
        type={type}
        aria-invalid={Boolean(error) || undefined}
        className={cn('rounded-md bg-background', className)}
        {...props}
      />
      {error ? (
        <p className="mt-1 text-xs text-destructive">{error}</p>
      ) : helperText ? (
        <p className="mt-1 text-xs text-muted-foreground">{helperText}</p>
      ) : null}
    </div>
  )
}

export { AppInput as Input }
export default AppInput
