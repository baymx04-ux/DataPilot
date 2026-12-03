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
      <div className="mb-4">
        <AlertTriangle className="w-8 h-8 text-danger" />
      </div>
      <h2 className="text-lg font-semibold text-text">{title}</h2>
      {description && (
        <p className="mt-2 text-text-muted max-w-xs">{description}</p>
      )}
      {error && (
        <p className="mt-3 text-xs text-danger bg-danger-soft rounded px-3 py-2 max-w-xs">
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
          <RefreshCw className="w-3 h-3 mr-1.5" />
          {retryLabel}
        </Button>
      )}
    </div>
  )
}
