import { useState, useCallback, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  datasetsApi,
  handleDatasetError,
  type DatasetDetail,
} from '../api/datasets'
import {
  conversationsApi,
  handleConversationError,
  type ConversationRead,
  type MessageRead,
} from '../api/conversations'
import type {
  AnalysisResultView,
  AnalysisVerificationStatus,
} from '../api/analysis'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { Badge } from '../components/ui/badge'
import { Textarea } from '../components/ui/input'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton, SkeletonTable } from '../components/ui/skeleton'
import { StatusIndicator } from '../components/ui/status-indicator'
import { VerificationSummary } from '../components/analysis/verification-summary'
import { ChartPanel } from '../components/analysis/chart-panel'
import { MethodDetails } from '../components/analysis/method-details'
import {
  FileText,
  ChevronLeft,
  Send,
  AlertCircle,
  Clock,
} from 'lucide-react'

function formatDate(isoString: string): string {
  return new Date(isoString).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function formatFileSize(bytes: number | null): string {
  if (bytes === null || bytes === undefined) return '—'
  const mb = bytes / (1024 * 1024)
  if (mb >= 1) return `${mb.toFixed(2)} MB`
  const kb = bytes / 1024
  if (kb >= 1) return `${kb.toFixed(2)} KB`
  return `${bytes} bytes`
}

function escapeHtml(text: string): string {
  const div = document.createElement('div')
  div.textContent = text
  return div.innerHTML
}

const VERIFICATION_STATUSES: AnalysisVerificationStatus[] = [
  'verified',
  'mismatch',
  'not_applicable',
  'unverified',
  'verification_error',
]

/** Never trust the status string blindly; unknown values degrade safely. */
function toVerificationStatus(
  value: string | null
): AnalysisVerificationStatus {
  return value && (VERIFICATION_STATUSES as string[]).includes(value)
    ? (value as AnalysisVerificationStatus)
    : 'not_applicable'
}

/** Header showing dataset context with a link back to the dataset detail. */
function DatasetContextHeader({
  dataset,
  onBack,
}: {
  dataset: DatasetDetail
  onBack: () => void
}) {
  return (
    <div className="flex items-center gap-4 mb-6">
      <Button
        type="button"
        variant="ghost"
        size="sm"
        onClick={onBack}
        className="flex-shrink-0"
      >
        <ChevronLeft className="w-4 h-4 mr-2" />
        Back to dataset
      </Button>
      <div className="flex-1">
        <h1 className="text-xl font-semibold text-text">
          {escapeHtml(dataset.name)}
        </h1>
        <p className="text-xs text-text-muted truncate max-w-xs">
          {escapeHtml(dataset.original_filename)}
        </p>
      </div>
      <div className="flex gap-2">
        <Badge variant="outline" className="text-xs">
          {formatFileSize(dataset.file_size_bytes)}
        </Badge>
        <Badge variant="outline" className="text-xs">
          {dataset.row_count ?? '—'} rows
        </Badge>
        <Badge variant="outline" className="text-xs">
          {dataset.column_count ?? '—'} cols
        </Badge>
        <StatusIndicator
          status={
            dataset.status === 'uploaded'
              ? 'ok'
              : (dataset.status as
                  | 'verified'
                  | 'mismatch'
                  | 'not_applicable'
                  | 'unverified'
                  | 'verification_error'
                  | 'ok'
                  | 'error'
                  | 'pending'
                  | 'warning')
          }
          label={dataset.status}
        />
      </div>
    </div>
  )
}

/** Prominent results canvas — the main visual emphasis of the workspace. */
function ResultsCanvas({
  result,
  loading,
  error,
  onRetry,
}: {
  result: AnalysisResultView | null
  loading: boolean
  error: string | null
  onRetry: () => void
}) {
  if (loading) {
    return (
      <Card className="p-6 h-full flex flex-col">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 rounded-md bg-surface-muted text-text-secondary">
            <FileText className="w-5 h-5" />
          </div>
          <h2 className="text-sm font-semibold text-text">Analysis results</h2>
        </div>
        <Skeleton className="w-3/4 h-6 mb-3" />
        <Skeleton className="w-1/2 h-4 mb-3" />
        <SkeletonTable rows={4} columns={4} />
      </Card>
    )
  }

  if (error) {
    return (
      <Card className="p-6 h-full flex flex-col">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 rounded-md bg-surface-muted text-text-secondary">
            <FileText className="w-5 h-5" />
          </div>
          <h2 className="text-sm font-semibold text-text">Analysis results</h2>
        </div>
        <ErrorState
          title="Analysis failed"
          description="The analysis could not be completed. Please try again."
          error={error}
          onRetry={onRetry}
        />
      </Card>
    )
  }

  if (!result) {
    return (
      <Card className="p-6 h-full flex flex-col items-center justify-center">
        <div className="p-3 rounded-md bg-surface-muted text-text-secondary">
          <FileText className="w-6 h-6" />
        </div>
        <h2 className="text-sm font-semibold text-text mt-4">
          No analysis yet
        </h2>
        <p className="text-xs text-text-muted max-w-xs text-center mt-2">
          Ask a question about this dataset to start an analysis.
        </p>
      </Card>
    )
  }

  return (
    <Card className="p-6 h-full flex flex-col">
      <div className="flex items-center gap-3 mb-4">
        <div className="p-2 rounded-md bg-primary-soft text-primary">
          <FileText className="w-5 h-5" />
        </div>
        <h2 className="text-sm font-semibold text-text">Analysis results</h2>
      </div>

      <div className="flex-1 space-y-4">
        {/* Direct answer (React escapes text; newlines preserved) */}
        <div className="text-sm text-text leading-relaxed max-w-none">
          <p className="whitespace-pre-wrap">{result.answer}</p>
        </div>

        {/* Verification summary */}
        <VerificationSummary
          status={result.verificationStatus}
          metricName={result.verificationMetricName}
          explanation={result.verificationExplanation}
          primaryValue={result.verificationPrimaryValue}
          independentValue={result.verificationIndependentValue}
        />

        {/* Chart panel — rendered only when a validated chart spec exists */}
        {result.chartSpec && <ChartPanel spec={result.chartSpec} />}

        {/* Result table — rendered only when the sandbox result is tabular */}
        {result.table.columns.length > 0 && (
          <Card className="p-0 mb-6">
            <div className="overflow-x-auto p-4">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr>
                    {result.table.columns.map((col) => (
                      <th
                        key={col}
                        scope="col"
                        className="pb-2 font-medium text-text-muted"
                      >
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.table.rows.map((row, rowIdx) => (
                    <tr key={rowIdx} className="border-t border-border">
                      {row.map((cell, cellIdx) => (
                        <td
                          key={cellIdx}
                          className="py-3 text-text max-w-[150px] truncate"
                          title={cell}
                        >
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              {result.table.truncated && (
                <p className="mt-2 text-xs text-text-muted">
                  Showing a truncated view of the result.
                </p>
              )}
            </div>
          </Card>
        )}

        {/* Method details — collapsible */}
        {result.methodDetails && (
          <MethodDetails
            assumptions={result.methodDetails.assumptions}
            limitations={result.methodDetails.limitations}
            steps={result.methodDetails.steps}
            requiredColumns={result.methodDetails.required_columns}
            intent={result.methodDetails.intent}
            understoodQuestion={result.methodDetails.understood_question}
          />
        )}
      </div>
    </Card>
  )
}

/** Individual message bubble in the conversation thread. */
function MessageBubble({ message }: { message: MessageRead }) {
  const isUser = message.role === 'user'
  return (
    <div
      className={`flex ${
        isUser ? 'justify-end' : 'justify-start'
      } mb-4`}
    >
      <div
        className={`max-w-[80%] rounded-lg px-3 py-2 text-sm ${
          isUser
            ? 'bg-primary-soft text-primary'
            : 'bg-surface border border-border text-text'
        }`}
      >
        <p className="whitespace-pre-wrap">{escapeHtml(message.content)}</p>
        <p className="text-[10px] text-text-muted mt-1">
          {formatDate(message.created_at)}
        </p>
      </div>
    </div>
  )
}

/** Conversation thread panel (secondary area on desktop). */
function ConversationThread({
  messages,
  onAsk,
  disabled,
}: {
  messages: MessageRead[]
  onAsk: (question: string) => void
  disabled: boolean
}) {
  const [question, setQuestion] = useState('')

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault()
    const trimmed = question.trim()
    if (!trimmed || disabled) return
    onAsk(trimmed)
    setQuestion('')
  }

  return (
    <Card className="p-6 h-full flex flex-col">
      <div className="flex items-center gap-3 mb-4">
        <div className="p-2 rounded-md bg-surface-muted text-text-secondary">
          <Clock className="w-5 h-5" />
        </div>
        <h2 className="text-sm font-semibold text-text">Conversation</h2>
      </div>

      <div className="flex-1 overflow-y-auto space-y-4 pb-4">
        {messages.length === 0 ? (
          <div className="text-center py-8">
            <p className="text-sm text-text-muted">
              No messages yet. Ask a question to start.
            </p>
          </div>
        ) : (
          messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))
        )}
      </div>

      <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-2">
        <Textarea
          id="question-composer"
          label="Ask a question about this dataset"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          disabled={disabled}
          placeholder="e.g. What is the average revenue by product?"
          className="min-h-[100px] md:min-h-[120px]"
        />
        <div className="flex items-center justify-between">
          <p className="text-xs text-text-muted">
            {question.length} / 50000 characters
          </p>
          <Button
            type="submit"
            disabled={disabled || question.trim().length === 0}
            className="flex-shrink-0"
          >
            <Send className="w-4 h-4 mr-2" />
            Send
          </Button>
        </div>
      </form>
    </Card>
  )
}

export default function AnalysisWorkspace() {
  const { datasetId } = useParams()
  const navigate = useNavigate()

  const [dataset, setDataset] = useState<DatasetDetail | null>(null)
  const [conversation, setConversation] = useState<ConversationRead | null>(
    null
  )
  const [messages, setMessages] = useState<MessageRead[]>([])
  const [result, setResult] = useState<AnalysisResultView | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)

  const loadDataset = useCallback(async () => {
    if (!datasetId) return
    try {
      const detail = await datasetsApi.get(datasetId)
      setDataset(detail)
    } catch (err) {
      setError(handleDatasetError(err).message)
    }
  }, [datasetId])

  const loadConversation = useCallback(async () => {
    if (!datasetId) return
    try {
      const conversations = await conversationsApi.list()
      const existing = conversations.find(
        (c) => c.dataset_id === datasetId
      )
      if (existing) {
        setConversation(existing)
        const msgList = await conversationsApi.getMessages(existing.id)
        setMessages(msgList)
      }
    } catch (err) {
      setError(handleConversationError(err).message)
    }
  }, [datasetId])

  useEffect(() => {
    loadDataset()
    loadConversation()
  }, [loadDataset, loadConversation])

  const handleAsk = useCallback(
    async (question: string) => {
      if (!datasetId) return

      setError(null)
      setResult(null)
      setSending(true)

      try {
        // Ensure a conversation exists for this dataset.
        let conv = conversation
        if (!conv) {
          const created = await conversationsApi.create({
            dataset_id: datasetId,
            title: question.length > 40
              ? `${question.slice(0, 37)}…`
              : question,
          })
          conv = created
          setConversation(created)
          setMessages([])
        }

        // Add the user message.
        const userMessage = await conversationsApi.addMessage(conv.id, {
          role: 'user',
          content: question,
        })
        setMessages((prev) => [...prev, userMessage])

        // Trigger the real analysis pipeline via the backend.
        const analysisResult = await conversationsApi.analyze(conv.id, {
          role: 'user',
          content: question,
        })

        // Map the backend analysis result into the workspace view. Every
        // field comes from actual backend output; nothing is synthesized.
        const verification = analysisResult.verification
        const view: AnalysisResultView = {
          question,
          answer: analysisResult.answer ?? 'No answer returned.',
          table:
            analysisResult.table ?? { columns: [], rows: [], truncated: false },
          verificationStatus: toVerificationStatus(
            analysisResult.verification_status
          ),
          verificationExplanation:
            verification?.explanation ??
            analysisResult.error_message ??
            `Analysis ${analysisResult.status}. Run ID: ${analysisResult.run_id}`,
          verificationMetricName: verification?.metric_name ?? null,
          verificationPrimaryValue: verification?.primary_value ?? null,
          verificationIndependentValue:
            verification?.independent_value ?? null,
          chartSpec: analysisResult.chart_spec,
          methodDetails: analysisResult.method_details,
        }
        setResult(view)

        // Add the assistant message.
        const assistantMessage = await conversationsApi.addMessage(conv.id, {
          role: 'assistant',
          content: analysisResult.answer ?? 'No answer returned.',
        })
        setMessages((prev) => [...prev, assistantMessage])
      } catch (err) {
        setError(handleConversationError(err).message)
      } finally {
        setSending(false)
      }
    },
    [conversation, datasetId]
  )

  if (error) {
    return (
      <ErrorState
        title="Unable to load workspace"
        description="Please check your connection and try again."
        error={error}
        onRetry={() => {
          loadDataset()
          loadConversation()
        }}
      />
    )
  }

  if (!dataset) {
    return (
      <div className="flex h-screen flex-col items-center justify-center">
        <Skeleton className="w-48 h-6" />
      </div>
    )
  }

  return (
    <div className="space-y-0">
      {/* Dataset context header */}
      <DatasetContextHeader
        dataset={dataset}
        onBack={() => navigate(`/datasets/${datasetId}`)}
      />

      <div
        className="grid gap-6 md:grid-cols-12 h-[calc(100vh-14rem)] max-h-[calc(100vh-14rem)]"
      >
        {/* Results canvas — larger area, more visual emphasis */}
        <div className="md:col-span-7">
          <ResultsCanvas
            result={result}
            loading={sending && !result}
            error={error}
            onRetry={() => {
              loadDataset()
              loadConversation()
            }}
          />
        </div>

        {/* Conversation thread + composer — secondary area */}
        <div className="md:col-span-5">
          <ConversationThread
            messages={messages}
            onAsk={handleAsk}
            disabled={sending}
          />
        </div>
      </div>

      {/* Global error banner (non-fatal, e.g. conversation load failure) */}
      {error && !result && !sending && (
        <div className="mt-4 p-3 rounded-md border border-danger bg-danger-soft">
          <div className="flex items-start gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5 text-danger" />
            <p className="text-sm text-danger">{error}</p>
          </div>
        </div>
      )}
    </div>
  )
}
