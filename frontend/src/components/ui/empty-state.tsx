import * as React from 'react'
import { Inbox, Upload } from 'lucide-react'

export interface EmptyStateProps {
  title: string
  description?: string
  icon?: React.ReactNode
  action?: React.ReactNode
}

const DEFAULT_ICON = (
  <Inbox className="w-8 h-8 text-text-muted" />
)

export function EmptyState({
  title,
  description,
  icon = DEFAULT_ICON,
  action,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-12 text-center">
      <div className="mb-4">{icon}</div>
      <h2 className="text-lg font-semibold text-text">{title}</h2>
      {description && (
        <p className="mt-2 text-text-muted max-w-xs">{description}</p>
      )}
      {action && <div className="mt-6">{action}</div>}
    </div>
  )
}

export interface EmptyDatasetStateProps {
  action?: React.ReactNode
}

export function EmptyDatasetState({
  action,
}: EmptyDatasetStateProps) {
  return (
    <EmptyState
      title="Start with a CSV file"
      description="Upload a CSV file to begin analysing your data."
      icon={
        <Upload className="w-8 h-8 text-text-muted" />
      }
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
