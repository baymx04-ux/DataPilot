import { useEffect, useState } from 'react'
import {
  conversationsApi,
  handleConversationError,
  type ConversationRead,
} from '../api'

export default function History() {
  const [conversations, setConversations] = useState<ConversationRead[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    const load = async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await conversationsApi.list()
        if (!cancelled) setConversations(data)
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

  return (
    <div>
      <h1 className="text-2xl font-semibold text-text mb-2">Analysis history</h1>
      <p className="text-text-muted mb-6">
        Revisit previous analysis runs and their verification status.
      </p>

      {loading && <p className="text-text-muted">Loading...</p>}

      {error && (
        <p className="mt-2 text-xs text-danger">{error}</p>
      )}

      {!loading && conversations.length === 0 && (
        <div className="p-4 rounded-md border border-border bg-surface">
          <p className="text-text-muted text-sm">
            No analysis history yet.
          </p>
        </div>
      )}

      {!loading && conversations.length > 0 && (
        <div className="space-y-2">
          {conversations.map((conv) => (
            <div key={conv.id} className="p-3 rounded-md border border-border bg-surface">
              <h3 className="text-sm font-semibold text-text">{conv.title || 'Untitled'}</h3>
              <p className="text-xs text-text-muted">
                Dataset: {conv.dataset_id}
              </p>
              <p className="text-xs text-text-muted">
                {new Date(conv.created_at).toLocaleString()}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
