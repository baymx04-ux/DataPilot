import type { ReactNode } from 'react'
import { Inbox, Upload } from 'lucide-react'

export interface EmptyStateProps {
  title: string
  description?: string
  icon?: ReactNode
  action?: ReactNode
}

const DEFAULT_ICON = (
  <Inbox className="h-8 w-8 text-text-secondary" aria-hidden="true" />
)

export function EmptyState({
  title,
  description,
  icon = DEFAULT_ICON,
  action,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-10 text-center sm:p-12">
      <div
        className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-surface-muted"
        aria-hidden="true"
      >
        {icon}
      </div>
      <h2 className="text-base font-semibold text-text">{title}</h2>
      {description && (
        <p className="mt-1 max-w-sm text-sm text-text-muted">{description}</p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

export interface EmptyDatasetStateProps {
  action?: ReactNode
}

export function EmptyDatasetState({ action }: EmptyDatasetStateProps) {
  return (
    <EmptyState
      title="Start with a CSV file"
      description="Upload a CSV file to begin analyzing your data."
      icon={<Upload className="h-6 w-6 text-text-secondary" aria-hidden="true" />}
      action={action}
    />
  )
}

export interface EmptyAnalysisStateProps extends EmptyStateProps {}

export function EmptyAnalysisState() {
  return (
    <EmptyState
      title="No analysis history yet"
      description="Ask a question about your data to create an analysis."
    />
  )
}
