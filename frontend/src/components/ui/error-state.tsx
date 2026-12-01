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
        <button
          key="retry"
          onClick={onRetry}
          className="mt-4 inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-4 py-2 text-sm font-medium text-text hover:bg-surface-muted transition-colors"
        >
          <RefreshCw className="w-3 h-3" />
          {retryLabel}
        </button>
      )}
    </div>
  )
}
