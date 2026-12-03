import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'

const badgeVariants = cva(
  'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none',
  {
    variants: {
      variant: {
        default: 'border-border text-text-secondary bg-surface-muted',
        secondary: 'border-border text-text-secondary bg-surface-muted',
        destructive: 'border-danger/50 text-danger bg-danger-soft',
        outline: 'border-border text-text-secondary',
        success: 'border-success/30 text-success bg-success-soft',
        warning: 'border-warning/30 text-warning bg-warning-soft',
        info: 'border-info/30 text-info bg-info-soft',
        primary: 'border-primary/30 text-primary bg-primary-soft',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <span className={badgeVariants({ variant, className })} {...props} />
  )
}
