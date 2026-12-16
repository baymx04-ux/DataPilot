import { useState, useCallback, useEffect, useRef } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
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
  MessageSquare,
  Loader2,
} from 'lucide-react'
import {
  formatDateTime,
  formatFileSize,
  formatNumber,
} from '../lib/format'
import { getStatusDisplay } from '../lib/status'

const MAX_QUESTION_LENGTH = 50_000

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

function isNumericCell(value: string): boolean {
  const trimmed = value.trim()
  if (!trimmed) return false
  return /^-?[\d,]+(\.\d+)?%?$/.test(trimmed)
}

/** Header showing dataset context with a link back to the dataset detail. */
function DatasetContextHeader({
  dataset,
  onBack,
}: {
  dataset: DatasetDetail
  onBack: () => void
}) {
  const datasetStatus = getStatusDisplay(dataset.status)
  return (
    <div className="mb-6 flex flex-wrap items-center gap-x-4 gap-y-3">
      <Button
        type="button"
        variant="ghost"
        size="sm"
        onClick={onBack}
        className="shrink-0"
      >
        <ChevronLeft className="mr-1.5 h-4 w-4" aria-hidden="true" />
        Back to dataset
      </Button>
      <div className="min-w-0 flex-1 basis-60">
        <h1
          className="truncate text-2xl font-semibold text-text"
          title={dataset.name}
        >
          {dataset.name}
        </h1>
        {dataset.original_filename !== dataset.name && (
          <p
            className="truncate text-sm text-text-muted"
            title={dataset.original_filename}
          >
            {dataset.original_filename}
          </p>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline" className="text-xs">
          {formatFileSize(dataset.file_size_bytes)}
        </Badge>
        <Badge variant="outline" className="text-xs">
          {formatNumber(dataset.row_count)} rows
        </Badge>
        <Badge variant="outline" className="text-xs">
          {formatNumber(dataset.column_count)} columns
        </Badge>
        <StatusIndicator
          status={datasetStatus.status}
          label={datasetStatus.label}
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
      <Card className="flex h-full min-h-0 flex-col overflow-hidden p-6">
        <div className="mb-4 flex items-center gap-3">
          <div className="rounded-md bg-surface-muted p-2 text-text-secondary">
            <FileText className="h-5 w-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-semibold text-text">Analysis results</h2>
        </div>
        <p
          role="status"
          className="mb-4 flex items-center gap-2 text-sm text-text-secondary"
        >
          <Loader2 className="h-4 w-4 animate-spin text-primary" aria-hidden="true" />
          Analyzing your question. This can take a moment.
        </p>
        <Skeleton className="mb-3 h-6 w-3/4" />
        <Skeleton className="mb-3 h-4 w-1/2" />
        <SkeletonTable rows={4} columns={4} />
      </Card>
    )
  }

  if (error) {
    return (
      <Card className="flex h-full min-h-0 flex-col overflow-hidden p-6">
        <div className="mb-4 flex items-center gap-3">
          <div className="rounded-md bg-surface-muted p-2 text-text-secondary">
            <FileText className="h-5 w-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-semibold text-text">Analysis results</h2>
        </div>
        <ErrorState
          title="Analysis could not be completed"
          description="The analysis did not finish. You can retry or rephrase your question."
          error={error}
          onRetry={onRetry}
          retryLabel="Retry analysis"
        />
      </Card>
    )
  }

  if (!result) {
    return (
      <Card className="flex h-full min-h-0 flex-col items-center justify-center overflow-hidden p-6">
        <div className="rounded-md bg-surface-muted p-3 text-text-secondary">
          <FileText className="h-6 w-6" aria-hidden="true" />
        </div>
        <h2 className="mt-4 text-sm font-semibold text-text">
          No analysis yet
        </h2>
        <p className="mt-2 max-w-xs text-center text-sm text-text-muted">
          Ask a question about this dataset to start an analysis.
        </p>
      </Card>
    )
  }

  const tableColumns = result.table.columns
  const numericColumns = tableColumns.map((_, colIdx) => {
    const cells = result.table.rows
      .map((row) => row[colIdx] ?? '')
      .filter((cell) => cell.trim().length > 0)
    return cells.length > 0 && cells.every((cell) => isNumericCell(cell))
  })

  return (
    <Card className="flex h-full min-h-0 flex-col overflow-hidden p-6">
      <div className="mb-4 flex items-center gap-3">
        <div className="rounded-md bg-primary-soft p-2 text-primary">
          <FileText className="h-5 w-5" aria-hidden="true" />
        </div>
        <h2 className="text-sm font-semibold text-text">Analysis results</h2>
      </div>

      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto pr-1 [scrollbar-gutter:stable]">
        {/* Direct answer (React escapes text; newlines preserved) */}
        <div className="max-w-none text-sm leading-relaxed text-text">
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
          <Card>
            <div className="overflow-x-auto p-4">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr>
                    {tableColumns.map((col, colIdx) => (
                      <th
                        key={col}
                        scope="col"
                        className={`pb-2 font-medium text-text-muted ${
                          numericColumns[colIdx] ? 'text-right' : ''
                        }`}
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
                          className={`max-w-[180px] truncate py-3 text-text ${
                            numericColumns[cellIdx]
                              ? 'text-right tabular-nums'
                              : ''
                          }`}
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

/** Individual message in the conversation thread. */
function MessageBubble({ message }: { message: MessageRead }) {
  const isUser = message.role === 'user'
  const content = message.content?.trim()
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`min-w-0 max-w-[90%] rounded-lg px-3.5 py-2.5 text-sm ${
          isUser
            ? 'rounded-br-sm border border-primary/20 bg-primary-soft text-text'
            : 'rounded-bl-sm border border-border bg-surface text-text'
        }`}
      >
        <p className="sr-only">{isUser ? 'You' : 'DataPilot'}</p>
        {content ? (
          <p className="whitespace-pre-wrap break-words leading-relaxed">
            {message.content}
          </p>
        ) : (
          <p className="text-sm italic text-text-muted">
            No message content was recorded.
          </p>
        )}
        <p className="mt-1 text-[11px] text-text-secondary">
          {formatDateTime(message.created_at)}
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
  onAsk: (question: string) => Promise<boolean>
  disabled: boolean
}) {
  const [question, setQuestion] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const messagesRef = useRef<HTMLDivElement>(null)

  // Keep the newest message visible whenever messages are added or loaded.
  useEffect(() => {
    const container = messagesRef.current
    if (container) {
      container.scrollTop = container.scrollHeight
    }
  }, [messages.length])

  const busy = disabled || submitting

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    const trimmed = question.trim()
    if (!trimmed || busy) return
    setSubmitting(true)
    try {
      const sent = await onAsk(trimmed)
      // Preserve the draft if the request failed so it can be retried.
      if (sent) setQuestion('')
    } finally {
      setSubmitting(false)
    }
  }

  const atLimit = question.length >= MAX_QUESTION_LENGTH

  return (
    <Card className="flex min-h-0 flex-col overflow-hidden md:h-full">
      <div className="flex shrink-0 items-center gap-3 border-b border-border px-5 py-4">
        <div className="rounded-md bg-surface-muted p-2 text-text-secondary">
          <MessageSquare className="h-5 w-5" aria-hidden="true" />
        </div>
        <div className="min-w-0">
          <h2 className="text-sm font-semibold text-text">Conversation</h2>
          {messages.length > 0 && (
            <p className="text-xs text-text-muted">
              {messages.length}{' '}
              {messages.length === 1 ? 'message' : 'messages'}
            </p>
          )}
        </div>
      </div>

      <div
        ref={messagesRef}
        role="log"
        aria-label="Conversation messages"
        className="max-h-[55vh] min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain px-5 py-4 [scrollbar-gutter:stable] md:max-h-none"
      >
        {messages.length === 0 ? (
          <div className="flex h-full min-h-[8rem] items-center justify-center text-center">
            <p className="max-w-xs text-sm text-text-muted">
              No messages yet. Ask a question below to start an analysis.
            </p>
          </div>
        ) : (
          messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))
        )}
      </div>

      <form
        onSubmit={(event) => void handleSubmit(event)}
        className="flex shrink-0 flex-col gap-2 border-t border-border bg-surface px-5 py-4"
      >
        <Textarea
          id="question-composer"
          label="Your question"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          disabled={busy}
          maxLength={MAX_QUESTION_LENGTH}
          placeholder="Ask a question about this dataset…"
          className="min-h-[96px] max-h-48 resize-y md:min-h-[112px]"
        />
        <div className="flex items-center justify-between gap-3">
          {question.length > 0 ? (
            <p
              className={`text-xs tabular-nums ${
                atLimit ? 'text-danger' : 'text-text-muted'
              }`}
            >
              {question.length.toLocaleString()} /{' '}
              {MAX_QUESTION_LENGTH.toLocaleString()} characters
            </p>
          ) : (
            <span />
          )}
          <Button type="submit" disabled={busy || question.trim().length === 0}>
            {busy ? (
              <Loader2
                className="mr-2 h-4 w-4 animate-spin"
                aria-hidden="true"
              />
            ) : (
              <Send className="mr-2 h-4 w-4" aria-hidden="true" />
            )}
              {busy ? 'Analyzing…' : 'Send'}
          </Button>
        </div>
      </form>
    </Card>
  )
}

function WorkspaceSkeleton() {
  return (
    <div className="space-y-6" role="status" aria-label="Loading workspace">
      <div className="flex flex-wrap items-center gap-3">
        <Skeleton className="h-8 w-36" />
        <div className="space-y-2">
          <Skeleton className="h-6 w-56" />
          <Skeleton className="h-3 w-40" />
        </div>
      </div>
      <div className="grid gap-6 md:grid-cols-12">
        <Card className="p-6 md:col-span-7">
          <Skeleton className="mb-4 h-5 w-40" />
          <Skeleton className="mb-3 h-4 w-3/4" />
          <SkeletonTable rows={5} columns={4} />
        </Card>
        <Card className="p-5 md:col-span-5">
          <Skeleton className="mb-4 h-5 w-32" />
          <Skeleton className="mb-3 h-16 w-full" />
          <Skeleton className="h-24 w-full" />
        </Card>
      </div>
    </div>
  )
}

export default function AnalysisWorkspace() {
  const { datasetId } = useParams()
  const [searchParams] = useSearchParams()
  const conversationParam = searchParams.get('conversation')
  const navigate = useNavigate()

  const [dataset, setDataset] = useState<DatasetDetail | null>(null)
  const [loadingDataset, setLoadingDataset] = useState(true)
  const [conversation, setConversation] = useState<ConversationRead | null>(
    null
  )
  const [messages, setMessages] = useState<MessageRead[]>([])
  const [result, setResult] = useState<AnalysisResultView | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [conversationError, setConversationError] = useState<string | null>(
    null
  )
  const [analysisError, setAnalysisError] = useState<string | null>(null)
  const [failedQuestion, setFailedQuestion] = useState<string | null>(null)
  const [sending, setSending] = useState(false)

  const datasetRequestRef = useRef(0)
  const conversationRequestRef = useRef(0)

  const loadDataset = useCallback(async () => {
    if (!datasetId) return
    const requestId = ++datasetRequestRef.current
    setLoadingDataset(true)
    setError(null)
    try {
      const detail = await datasetsApi.get(datasetId)
      if (requestId !== datasetRequestRef.current) return
      setDataset(detail)
    } catch (err) {
      if (requestId !== datasetRequestRef.current) return
      setError(handleDatasetError(err).message)
    } finally {
      if (requestId === datasetRequestRef.current) {
        setLoadingDataset(false)
      }
    }
  }, [datasetId])

  const loadConversation = useCallback(async () => {
    if (!datasetId) return
    const requestId = ++conversationRequestRef.current
    setConversationError(null)
    try {
      let target: ConversationRead | null = null
      if (conversationParam) {
        target = await conversationsApi.get(conversationParam)
        if (requestId !== conversationRequestRef.current) return
        if (target.dataset_id !== datasetId) {
          setConversation(null)
          setMessages([])
          setConversationError(
            'The requested conversation does not belong to this dataset.'
          )
          return
        }
      } else {
        const conversations = await conversationsApi.list()
        if (requestId !== conversationRequestRef.current) return
        target = conversations.find((c) => c.dataset_id === datasetId) ?? null
      }

      if (requestId !== conversationRequestRef.current) return
      setConversation(target)
      if (target) {
        const msgList = await conversationsApi.getMessages(target.id)
        if (requestId !== conversationRequestRef.current) return
        setMessages(msgList)
      } else {
        setMessages([])
      }
    } catch (err) {
      if (requestId !== conversationRequestRef.current) return
      setConversation(null)
      setMessages([])
      setConversationError(handleConversationError(err).message)
    }
  }, [datasetId, conversationParam])

  useEffect(() => {
    setError(null)
    setConversationError(null)
    setResult(null)
    setAnalysisError(null)
    setFailedQuestion(null)
    setConversation(null)
    setMessages([])
    void loadDataset()
    void loadConversation()
    return () => {
      datasetRequestRef.current += 1
      conversationRequestRef.current += 1
    }
  }, [loadDataset, loadConversation])

  const handleAsk = useCallback(
    async (question: string): Promise<boolean> => {
      if (!datasetId) return false

      setAnalysisError(null)
      setConversationError(null)
      setResult(null)
      setSending(true)

      let optimisticId: string | null = null
      try {
        // Ensure a conversation exists for this dataset.
        let conv = conversation
        if (!conv) {
          const created = await conversationsApi.create({
            dataset_id: datasetId,
            title:
              question.length > 40 ? `${question.slice(0, 37)}…` : question,
          })
          conv = created
          setConversation(created)
          setMessages([])
        }

        // Optimistically show the user message; POST /analyze persists both
        // the user message and the assistant message in PostgreSQL.
        const pendingId = `pending-user-${Date.now()}-${Math.random()
          .toString(36)
          .slice(2)}`
        optimisticId = pendingId
        setMessages((prev) => [
          ...prev,
          {
            id: pendingId,
            conversation_id: conv.id,
            role: 'user',
            content: question,
            metadata_json: null,
            created_at: new Date().toISOString(),
          },
        ])

        // Trigger the real analysis pipeline via the backend.
        const analysisResult = await conversationsApi.analyze(conv.id, {
          role: 'user',
          content: question,
        })

        // Refresh persisted messages from the backend to avoid duplicates.
        const updatedMessages = await conversationsApi.getMessages(conv.id)
        setMessages(updatedMessages)

        if (
          (analysisResult.status === 'failed' ||
            analysisResult.status === 'blocked') &&
          !analysisResult.answer
        ) {
          setFailedQuestion(question)
          setAnalysisError(
            analysisResult.error_message ??
              `The analysis ${getStatusDisplay(
                analysisResult.status
              ).label.toLowerCase()} before returning an answer. Run ID: ${analysisResult.run_id}`
          )
          return false
        }

        // Map the backend analysis result into the workspace view. Every
        // field comes from actual backend output; nothing is synthesized.
        const verification = analysisResult.verification
        const view: AnalysisResultView = {
          question,
          answer:
            analysisResult.answer ??
            analysisResult.error_message ??
            'No answer was returned.',
          table:
            analysisResult.table ?? { columns: [], rows: [], truncated: false },
          verificationStatus: toVerificationStatus(
            analysisResult.verification_status
          ),
          verificationExplanation:
            verification?.explanation ??
            analysisResult.error_message ??
            `Analysis status: ${getStatusDisplay(analysisResult.status).label}. Run ID: ${analysisResult.run_id}`,
          verificationMetricName: verification?.metric_name ?? null,
          verificationPrimaryValue: verification?.primary_value ?? null,
          verificationIndependentValue:
            verification?.independent_value ?? null,
          chartSpec: analysisResult.chart_spec,
          methodDetails: analysisResult.method_details,
        }
        setResult(view)
        setFailedQuestion(null)
        return true
      } catch (err) {
        // Remove the optimistic message; the backend never persisted it.
        if (optimisticId) {
          setMessages((prev) =>
            prev.filter((message) => message.id !== optimisticId)
          )
        }
        setFailedQuestion(question)
        setAnalysisError(handleConversationError(err).message)
        return false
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
          void loadDataset()
          void loadConversation()
        }}
      />
    )
  }

  if (loadingDataset || !dataset) {
    return <WorkspaceSkeleton />
  }

  return (
    <div>
      {/* Dataset context header */}
      <DatasetContextHeader
        dataset={dataset}
        onBack={() => navigate(`/datasets/${datasetId}`)}
      />

      {/* Non-fatal conversation load error */}
      {conversationError && (
        <div
          role="alert"
          className="mb-4 flex items-start gap-2 rounded-md border border-danger bg-danger-soft p-3"
        >
          <AlertCircle
            className="mt-0.5 h-4 w-4 shrink-0 text-danger"
            aria-hidden="true"
          />
          <div className="text-sm text-danger">
            <p>{conversationError}</p>
            <p className="mt-1 text-xs">
              You can still ask a new question below.
            </p>
          </div>
        </div>
      )}

      <div className="grid min-w-0 gap-6 md:h-[calc(100dvh-14rem)] md:min-h-[32rem] md:grid-cols-12 md:grid-rows-[minmax(0,1fr)]">
        {/* Results canvas — larger area, more visual emphasis */}
        <div className="min-h-0 min-w-0 md:col-span-7 md:h-full">
          <ResultsCanvas
            result={result}
            loading={sending && !result}
            error={analysisError}
            onRetry={() => {
              if (failedQuestion) {
                void handleAsk(failedQuestion)
              } else {
                setAnalysisError(null)
              }
            }}
          />
        </div>

        {/* Conversation thread + composer — secondary area */}
        <div className="min-h-0 min-w-0 md:col-span-5 md:h-full">
          <ConversationThread
            messages={messages}
            onAsk={handleAsk}
            disabled={sending}
          />
        </div>
      </div>
    </div>
  )
}
