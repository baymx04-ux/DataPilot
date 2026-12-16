import { Button } from './button'
import { AlertTriangle, RefreshCw } from 'lucide-react'

export interface ErrorStateProps {
  title: string
  description?: string
  error?: string
  onRetry?: () => void
  retryLabel?: string
}

export function ErrorState({
  title,
  description,
  error,
  onRetry,
  retryLabel = 'Retry',
}: ErrorStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center">
      <div className="mb-4" aria-hidden="true">
        <AlertTriangle className="h-8 w-8 text-danger" />
      </div>
      <h2 className="text-lg font-semibold text-text">{title}</h2>
      {description && (
        <p className="mt-2 max-w-sm text-sm text-text-secondary">
          {description}
        </p>
      )}
      {error && (
        <p
          role="alert"
          className="mt-3 max-w-sm rounded-md border border-danger/30 bg-danger-soft px-3 py-2 text-xs text-danger"
        >
          {error}
        </p>
      )}
      {onRetry && (
        <Button
          key="retry"
          onClick={onRetry}
          variant="outline"
          className="mt-4"
        >
          <RefreshCw className="mr-1.5 h-3.5 w-3.5" aria-hidden="true" />
          {retryLabel}
        </Button>
      )}
    </div>
  )
}
