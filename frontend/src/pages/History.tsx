import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  conversationHistoryApi,
  handleConversationError,
  type ConversationHistoryItem,
} from '../api'
import { Card } from '../components/ui/card'
import { Button } from '../components/ui/button'
import { StatusIndicator } from '../components/ui/status-indicator'
import { ChevronRight } from 'lucide-react'
import { ErrorState } from '../components/ui/error-state'

function formatDate(isoString: string): string {
  return new Date(isoString).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function truncate(text: string | null | undefined, max: number): string {
  if (!text) return '—'
  if (text.length <= max) return text
  return text.slice(0, max) + '…'
}

export default function History() {
  const navigate = useNavigate()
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
  }, [navigate])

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

  const handleOpen = (item: ConversationHistoryItem) => {
    navigate(`/datasets/${item.dataset_id}/analysis`)
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-text mb-1">
          Analysis history
        </h1>
        <p className="text-text-muted">
          Revisit previous conversations and their analysis results.
        </p>
      </div>

      {loading && (
        <div className="flex items-center justify-center py-16">
          <p className="text-text-muted">Loading history…</p>
        </div>
      )}

      {!loading && error && (
        <ErrorState
          title="Unable to load history"
          description="Please check your connection and try again."
          error={error}
          onRetry={handleRetry}
        />
      )}

      {!loading && !error && items.length === 0 && (
        <Card className="p-8 text-center">
          <p className="text-text-muted text-sm">
            No conversation history yet.
          </p>
          <p className="text-text-muted text-xs mt-2">
            Upload a dataset and ask a question to start.
          </p>
        </Card>
      )}

      {!loading && !error && items.length > 0 && (
        <div className="space-y-3">
          {items.map((item) => (
            <Card
              key={item.id}
              className="p-4 cursor-pointer hover:border-primary/50 transition-colors"
              onClick={() => handleOpen(item)}
            >
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="flex-1">
                  <h3 className="text-sm font-semibold text-text truncate">
                    {item.title || 'Untitled conversation'}
                  </h3>
                  <p className="text-xs text-text-muted">
                    Dataset: {item.dataset_name}
                  </p>
                </div>
                <StatusIndicator
                  status={
                    item.analysis_status as
                      | 'verified'
                      | 'mismatch'
                      | 'not_applicable'
                      | 'unverified'
                      | 'verification_error'
                      | 'ok'
                      | 'error'
                      | 'pending'
                      | 'warning'
                  }
                  label={item.analysis_status ?? 'no analysis'}
                />
              </div>

              {item.analysis_question && (
                <div className="mb-3">
                  <p className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
                    Your question
                  </p>
                  <p className="text-sm text-text truncate">
                    {truncate(item.analysis_question, 120)}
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
                  {formatDate(item.created_at)}
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  className="flex items-center gap-1 px-2"
                  onClick={(e) => {
                    e.stopPropagation()
                    handleOpen(item)
                  }}
                >
                  <ChevronRight className="w-3 h-3" />
                  Open
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
