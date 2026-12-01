import { cva, type VariantProps } from 'class-variance-authority'

export const buttonVariants = cva(
  'inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50',
  {
    variants: {
      variant: {
        default: 'bg-primary text-primary-soft hover:bg-primary-hover',
        secondary: 'bg-surface-muted text-text hover:bg-surface-muted-hover',
        outline: 'border border-border bg-surface hover:bg-surface-muted',
        danger: 'bg-danger text-danger-soft hover:bg-danger-hover',
        ghost: 'hover:bg-surface-muted hover:text-text',
      },
      size: {
        default: 'h-9 px-4 py-2',
        sm: 'h-8 px-3 text-xs',
        lg: 'h-10 px-8 text-base',
      },
    },
    defaultVariants: {
      variant: 'default',
      size: 'default',
    },
  }
)

export interface ButtonVariantsProps extends VariantProps<typeof buttonVariants> {}
