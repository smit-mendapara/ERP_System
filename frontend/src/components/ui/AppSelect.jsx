import * as React from 'react'
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { cn } from '@/lib/utils'

function getNodeText(node) {
  if (node === null || node === undefined) return ''
  if (typeof node === 'string' || typeof node === 'number') return String(node)
  if (Array.isArray(node)) return node.map(getNodeText).join('')
  if (React.isValidElement(node)) return getNodeText(node.props.children)
  return ''
}

function flattenChildren(children) {
  const result = []
  React.Children.forEach(children, (child) => {
    if (!child) return
    if (Array.isArray(child)) {
      result.push(...flattenChildren(child))
    } else if (React.isValidElement(child)) {
      if (child.type === React.Fragment) {
        result.push(...flattenChildren(child.props.children))
      } else {
        result.push(child)
      }
    }
  })
  return result
}

export const AppSelect = React.forwardRef(function AppSelect(
  {
    name,
    id,
    value,
    defaultValue,
    onChange,
    onBlur,
    disabled = false,
    required = false,
    className = '',
    contentClassName = '',
    placeholder,
    options,
    children,
    label,
    error,
    helperText,
    'aria-label': ariaLabel,
    ...props
  },
  ref
) {
  const flatChildren = React.useMemo(() => flattenChildren(children), [children])

  const parsedItems = React.useMemo(() => {
    if (options && Array.isArray(options)) {
      return options.map((opt) => ({
        type: 'item',
        value: String(opt.value ?? ''),
        label: opt.label ?? opt.name ?? String(opt.value ?? ''),
        disabled: Boolean(opt.disabled),
        rawLabel: opt.label ?? opt.name ?? String(opt.value ?? ''),
      }))
    }

    const items = []
    flatChildren.forEach((child) => {
      if (!React.isValidElement(child)) return

      if (child.type === 'option') {
        const val = child.props.value !== undefined ? String(child.props.value) : getNodeText(child.props.children)
        items.push({
          type: 'item',
          value: val,
          label: getNodeText(child.props.children) || val,
          rawLabel: child.props.children,
          disabled: Boolean(child.props.disabled),
        })
      } else if (child.type === 'optgroup') {
        const subChildren = flattenChildren(child.props.children)
        items.push({
          type: 'group',
          label: child.props.label,
          children: subChildren
            .filter((c) => React.isValidElement(c) && c.type === 'option')
            .map((c) => {
              const val = c.props.value !== undefined ? String(c.props.value) : getNodeText(c.props.children)
              return {
                type: 'item',
                value: val,
                label: getNodeText(c.props.children) || val,
                rawLabel: c.props.children,
                disabled: Boolean(c.props.disabled),
              }
            }),
        })
      } else {
        items.push({
          type: 'custom',
          element: child,
        })
      }
    })
    return items
  }, [options, flatChildren])

  // Extract flat list of valid item values and labels for Base UI items metadata
  const baseUiItems = React.useMemo(() => {
    const list = []
    parsedItems.forEach((it) => {
      if (it.type === 'item') {
        list.push({ value: it.value, label: it.label })
      } else if (it.type === 'group' && it.children) {
        it.children.forEach((sub) => {
          list.push({ value: sub.value, label: sub.label })
        })
      }
    })
    return list
  }, [parsedItems])

  // Find placeholder / default label if an option with empty string value exists
  const emptyOption = baseUiItems.find((it) => it.value === '')
  const effectivePlaceholder = placeholder || (emptyOption ? emptyOption.label : 'Select...')

  // Normalize controlled vs uncontrolled value to string
  const isControlled = value !== undefined
  const normalizedValue = isControlled ? (value !== null && value !== undefined ? String(value) : '') : undefined
  const normalizedDefault = defaultValue !== undefined ? (defaultValue !== null ? String(defaultValue) : '') : undefined

  const handleValueChange = (newVal) => {
    if (onChange) {
      const v = newVal === null || newVal === undefined ? '' : String(newVal)
      const syntheticEvent = {
        target: { name, value: v, id },
        currentTarget: { name, value: v, id },
        preventDefault: () => {},
        stopPropagation: () => {},
      }
      onChange(syntheticEvent)
    }
  }

  const selectNode = (
    <Select
      name={name}
      value={normalizedValue}
      defaultValue={normalizedDefault}
      onValueChange={handleValueChange}
      disabled={disabled}
      required={required}
      inputRef={ref}
      items={baseUiItems}
      {...props}
    >
      <SelectTrigger
        id={id}
        aria-label={ariaLabel || label}
        className={cn(
          'w-full min-w-0 bg-background text-foreground font-normal rounded-lg border-border',
          error && 'border-destructive focus-visible:ring-destructive/20',
          className
        )}
        onBlur={onBlur}
      >
        <SelectValue placeholder={effectivePlaceholder} />
      </SelectTrigger>
      <SelectContent className={cn("max-h-60 overflow-y-auto min-w-(--anchor-width) w-max max-w-[calc(100vw-2rem)]", contentClassName)}>
        {parsedItems.map((item, idx) => {
          if (item.type === 'custom') {
            return React.cloneElement(item.element, { key: item.element.key || idx })
          }
          if (item.type === 'group') {
            return (
              <SelectGroup key={idx}>
                {item.label && <SelectLabel>{item.label}</SelectLabel>}
                {item.children.map((subItem, subIdx) => (
                  <SelectItem key={subIdx} value={subItem.value} disabled={subItem.disabled}>
                    {subItem.rawLabel}
                  </SelectItem>
                ))}
              </SelectGroup>
            )
          }
          return (
            <SelectItem key={idx} value={item.value} disabled={item.disabled}>
              {item.rawLabel}
            </SelectItem>
          )
        })}
      </SelectContent>
    </Select>
  )

  if (label || error || helperText) {
    return (
      <div className="w-full">
        {label && (
          <label htmlFor={id} className="block text-sm font-medium text-foreground mb-1">
            {label} {required && <span className="text-destructive">*</span>}
          </label>
        )}
        {selectNode}
        {error ? (
          <p className="mt-1 text-xs text-destructive">{error}</p>
        ) : helperText ? (
          <p className="mt-1 text-xs text-muted-foreground">{helperText}</p>
        ) : null}
      </div>
    )
  }

  return selectNode
})

export { AppSelect as Select }
export default AppSelect
