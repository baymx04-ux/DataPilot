import * as React from 'react'
import * as DialogPrimitive from '@radix-ui/react-dialog'
import { Button } from './button'

const DialogContent = React.forwardRef<
  React.ElementRef<typeof DialogPrimitive.Content>,
  React.ComponentPropsWithoutRef<typeof DialogPrimitive.Content>
>(({ className, children, ...props }, ref) => (
  <DialogPrimitive.Portal>
    <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-black/25 backdrop-blur-sm" />
    <DialogPrimitive.Content
      ref={ref}
      className={`
        relative z-50 w-full max-w-lg rounded-lg border border-border bg-surface shadow-lg
        ${className ?? ''}
      `}
      {...props}
    >
      {children}
      <DialogPrimitive.Close className="absolute right-2 top-2 rounded-sm opacity-50 ring-offset-transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none"
        aria-label="Close dialog"
      >
        <span className="w-4 h-4">×</span>
      </DialogPrimitive.Close>
    </DialogPrimitive.Content>
  </DialogPrimitive.Portal>
))
DialogContent.displayName = 'DialogContent'

export interface DialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title?: string
  description?: string
  footer?: React.ReactNode
  children: React.ReactNode
}

export function Dialog({
  open,
  onOpenChange,
  title,
  description,
  footer,
  children,
}: DialogProps) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        {title || description ? (
          <div className="px-6 py-4">
            {title ? (
              <DialogPrimitive.Title asChild>
                <h2 className="text-lg font-semibold text-text">{title}</h2>
              </DialogPrimitive.Title>
            ) : (
              <DialogPrimitive.Title className="sr-only">
                Dialog
              </DialogPrimitive.Title>
            )}
            {description ? (
              <DialogPrimitive.Description asChild>
                <p className="mt-1 text-sm text-text-muted">{description}</p>
              </DialogPrimitive.Description>
            ) : (
              <DialogPrimitive.Description className="sr-only">
                {title ?? 'Dialog'}
              </DialogPrimitive.Description>
            )}
          </div>
        ) : (
          <>
            <DialogPrimitive.Title className="sr-only">
              Dialog
            </DialogPrimitive.Title>
            <DialogPrimitive.Description className="sr-only">
              Dialog content
            </DialogPrimitive.Description>
          </>
        )}
        <div className="p-6">{children}</div>
        {footer ? (
          <div className="px-6 py-3 flex justify-end space-x-2">{footer}</div>
        ) : (
          <div className="px-6 py-3 flex justify-end space-x-2">
            <Button
              type="button"
              variant="ghost"
              onClick={() => onOpenChange(false)}
            >
              Cancel
            </Button>
          </div>
        )}
      </DialogContent>
    </DialogPrimitive.Root>
  )
}
