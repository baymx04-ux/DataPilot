import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  conversationHistoryApi,
  handleConversationError,
  type ConversationHistoryItem,
} from '../api'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { EmptyState } from '../components/ui/empty-state'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton } from '../components/ui/skeleton'
import { StatusIndicator } from '../components/ui/status-indicator'
import { ChevronRight, Upload } from 'lucide-react'
import { formatDateTime, truncateText } from '../lib/format'
import { getStatusDisplay } from '../lib/status'

export default function History() {
  const [items, setItems] = useState<ConversationHistoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await conversationHistoryApi.list()
      setItems(data)
    } catch (err) {
      setError(handleConversationError(err).message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    const run = async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await conversationHistoryApi.list()
        if (!cancelled) setItems(data)
      } catch (err) {
        if (!cancelled) setError(handleConversationError(err).message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void run()
    return () => {
      cancelled = true
    }
  }, [])

  if (loading) {
    return (
      <div className="space-y-3" role="status" aria-label="Loading analysis history">
        {[0, 1, 2].map((index) => (
          <Card key={index} className="space-y-3 p-4">
            <div className="flex items-center justify-between gap-3">
              <div className="space-y-2">
                <Skeleton className="h-4 w-48" />
                <Skeleton className="h-3 w-32" />
              </div>
              <Skeleton className="h-5 w-24" />
            </div>
            <Skeleton className="h-4 w-2/3" />
          </Card>
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <ErrorState
        title="Unable to load history"
        description={error}
        onRetry={load}
      />
    )
  }

  if (items.length === 0) {
    return (
      <Card>
        <EmptyState
          icon={<Upload className="h-8 w-8 text-text-secondary" aria-hidden="true" />}
          title="No analysis history yet"
          description="Upload a dataset, then ask a question to see your analyses here."
          action={
            <Button asChild>
              <Link to="/datasets">Go to datasets</Link>
            </Button>
          }
        />
      </Card>
    )
  }

  return (
    <div className="space-y-3">
      {items.map((item) => {
        const statusDisplay = getStatusDisplay(item.analysis_status)
        const showPreview =
          item.latest_message_preview &&
          item.latest_message_preview.trim() !==
            (item.analysis_question ?? '').trim()
        return (
          <Link
            key={item.id}
            to={`/datasets/${item.dataset_id}/analysis?conversation=${item.id}`}
            className="block rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
          >
            <Card className="p-4 transition-colors hover:border-primary/50">
              <div className="mb-2 flex items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <h3 className="truncate text-sm font-semibold text-text">
                    {item.title || 'Untitled analysis'}
                  </h3>
                  <p className="truncate text-xs text-text-muted">
                    Dataset: {item.dataset_name}
                  </p>
                </div>
                <StatusIndicator
                  status={statusDisplay.status}
                  label={statusDisplay.label}
                />
              </div>

              {item.analysis_question && (
                <div className="mb-3">
                  <p className="mb-1 text-xs font-medium text-text-secondary">
                    Your question
                  </p>
                  <p className="truncate text-sm text-text">
                    {truncateText(item.analysis_question, 120)}
                  </p>
                </div>
              )}

              {showPreview && (
                <div className="mb-3">
                  <p className="mb-1 text-xs font-medium text-text-secondary">
                    Latest message
                  </p>
                  <p className="truncate text-sm text-text-secondary">
                    {item.latest_message_preview}
                  </p>
                </div>
              )}

              <div className="flex items-center justify-between border-t border-border pt-3 text-xs">
                <span className="text-text-muted">
                  {formatDateTime(item.updated_at ?? item.created_at)}
                </span>
                <span className="inline-flex items-center gap-1 font-medium text-primary">
                  Open
                  <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
              </div>
            </Card>
          </Link>
        )
      })}
    </div>
  )
}
