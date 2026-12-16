import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  conversationHistoryApi,
  handleConversationError,
  type ConversationHistoryItem,
} from '../api'
import { Card } from '../components/ui/card'
import {
  StatusIndicator,
  type StatusIndicatorProps,
} from '../components/ui/status-indicator'
import { ChevronRight } from 'lucide-react'
import { ErrorState } from '../components/ui/error-state'
import { formatDateTime, truncateText } from '../lib/format'

function runStatusToIndicator(
  status: string | null
): StatusIndicatorProps['status'] {
  switch (status) {
    case 'completed':
      return 'ok'
    case 'failed':
      return 'error'
    case 'blocked':
      return 'warning'
    case 'pending':
    case 'running':
      return 'pending'
    case 'verified':
    case 'mismatch':
    case 'not_applicable':
    case 'unverified':
    case 'verification_error':
      return status
    default:
      return 'unverified'
  }
}

export default function History() {
  const [items, setItems] = useState<ConversationHistoryItem[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    const load = async () => {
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
    load()
    return () => {
      cancelled = true
    }
  }, [])

  const handleRetry = async () => {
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
  }

  return (
    <div className="space-y-6">
      {loading && (
        <div className="flex items-center justify-center py-16">
          <p className="text-text-muted">Loading history…</p>
        </div>
      )}

      {!loading && error && (
        <ErrorState
          title="Unable to load history"
          description={error}
          onRetry={handleRetry}
        />
      )}

      {!loading && !error && items.length === 0 && (
        <Card className="p-8 text-center">
          <p className="text-text-muted text-sm">
            No past analyses yet.
          </p>
          <p className="text-text-muted text-xs mt-2">
            Upload a dataset and ask a question to start.
          </p>
        </Card>
      )}

      {!loading && !error && items.length > 0 && (
        <div className="space-y-3">
          {items.map((item) => (
            <Link
              key={item.id}
              to={`/datasets/${item.dataset_id}/analysis?conversation=${item.id}`}
              className="block rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            >
              <Card className="p-4 hover:border-primary/50 transition-colors">
                <div className="flex items-start justify-between gap-3 mb-2">
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-semibold text-text truncate">
                      {item.title || 'Untitled analysis'}
                    </h3>
                    <p className="text-xs text-text-muted truncate">
                      Dataset: {item.dataset_name}
                    </p>
                  </div>
                  <StatusIndicator
                    status={runStatusToIndicator(item.analysis_status)}
                    label={item.analysis_status ?? 'no analysis'}
                  />
                </div>

                {item.analysis_question && (
                  <div className="mb-3">
                    <p className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
                      Your question
                    </p>
                    <p className="text-sm text-text truncate">
                      {truncateText(item.analysis_question, 120)}
                    </p>
                  </div>
                )}

                {item.latest_message_preview && (
                  <div className="mb-3">
                    <p className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
                      Latest message
                    </p>
                    <p className="text-sm text-text truncate">
                      {item.latest_message_preview}
                    </p>
                  </div>
                )}

                <div className="flex items-center justify-between pt-3 border-t border-border text-xs">
                  <span className="text-text-muted">
                    {formatDateTime(item.updated_at ?? item.created_at)}
                  </span>
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-primary">
                    Open
                    <ChevronRight className="w-3 h-3" aria-hidden="true" />
                  </span>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
