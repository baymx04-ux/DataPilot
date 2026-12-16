import { useState, useCallback, useEffect } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  datasetsApi,
  handleDatasetError,
  type DatasetDetail,
  type DatasetPreviewResponse,
  type DatasetProfileResponse,
} from '../api/datasets'
import {
  conversationHistoryApi,
  type ConversationHistoryItem,
} from '../api/conversations'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { Badge } from '../components/ui/badge'
import { Dialog } from '../components/ui/dialog'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '../components/ui/dropdown'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '../components/ui/tabs'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton, SkeletonTable } from '../components/ui/skeleton'
import {
  StatusIndicator,
  type StatusIndicatorProps,
} from '../components/ui/status-indicator'
import { Trash2, CheckCircle2 } from 'lucide-react'

function formatFileSize(bytes: number | null): string {
  if (bytes === null || bytes === undefined) return '—'
  const mb = bytes / (1024 * 1024)
  if (mb >= 1) return `${mb.toFixed(2)} MB`
  const kb = bytes / 1024
  if (kb >= 1) return `${kb.toFixed(2)} KB`
  return `${bytes} bytes`
}

function formatDate(isoString: string): string {
  return new Date(isoString).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function truncateValue(value: string, maxLen = 40): string {
  if (value.length <= maxLen) return value
  return `${value.slice(0, maxLen)}…`
}

function isNumeric(value: string): boolean {
  return /^-?\d+(\.\d+)?$/.test(value.trim())
}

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

function datasetStatusToIndicator(
  status: string
): StatusIndicatorProps['status'] {
  if (status === 'uploaded') return 'ok'
  if (status === 'failed' || status === 'error') return 'error'
  if (status === 'pending' || status === 'processing') return 'pending'
  return runStatusToIndicator(status)
}

interface ColumnProfileStats {
  inferredType?: string
  missingCount?: number
  missingPercentage?: number
  uniqueCount?: number
  samples?: string[]
}

function getColumnProfileStats(
  profileResponse: DatasetProfileResponse | null,
  column: string
): ColumnProfileStats {
  const raw = profileResponse?.profile
  if (!raw || typeof raw !== 'object') return {}
  const root = raw as Record<string, unknown>

  const columns = root.columns
  if (columns && typeof columns === 'object' && !Array.isArray(columns)) {
    const entry = (columns as Record<string, unknown>)[column]
    if (entry && typeof entry === 'object' && !Array.isArray(entry)) {
      const stats = entry as Record<string, unknown>
      return {
        inferredType:
          typeof stats.inferred_type === 'string'
            ? stats.inferred_type
            : undefined,
        missingCount:
          typeof stats.missing_count === 'number'
            ? stats.missing_count
            : undefined,
        missingPercentage:
          typeof stats.missing_percentage === 'number'
            ? stats.missing_percentage
            : undefined,
        uniqueCount:
          typeof stats.unique_count === 'number'
            ? stats.unique_count
            : undefined,
        samples: Array.isArray(stats.samples)
          ? stats.samples.map((value) => String(value))
          : undefined,
      }
    }
  }

  // Legacy profile shapes: { column: string[] } or { column: { samples: [] } }
  const legacy = root[column]
  if (Array.isArray(legacy)) {
    return { samples: legacy.map((value) => String(value)) }
  }
  if (legacy && typeof legacy === 'object') {
    const samples = (legacy as Record<string, unknown>).samples
    if (Array.isArray(samples)) {
      return { samples: samples.map((value) => String(value)) }
    }
  }
  return {}
}

export default function DatasetDetail() {
  const { datasetId } = useParams()
  const navigate = useNavigate()
  const [dataset, setDataset] = useState<DatasetDetail | null>(null)
  const [preview, setPreview] = useState<DatasetPreviewResponse | null>(null)
  const [profile, setProfile] = useState<DatasetProfileResponse | null>(null)
  const [conversationHistory, setConversationHistory] = useState<
    ConversationHistoryItem[]
  >([])
  const [previewPage, setPreviewPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)

  const loadData = useCallback(async () => {
    if (!datasetId) return
    setLoading(true)
    setError(null)
    try {
      // Fetch detail, preview, profile, and history concurrently.
      const [detail, previewData, profileData, historyItems] =
        await Promise.all([
          datasetsApi.get(datasetId),
          datasetsApi.preview(datasetId, previewPage, 25),
          datasetsApi.profile(datasetId),
          conversationHistoryApi.list(),
        ])
      setDataset(detail)
      setPreview(previewData)
      setProfile(profileData)
      setConversationHistory(historyItems)
    } catch (err) {
      setError(handleDatasetError(err).message)
    } finally {
      setLoading(false)
    }
  }, [datasetId, previewPage])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleDelete = async () => {
    if (!datasetId) return
    setDeleting(true)
    setDeleteError(null)
    try {
      await datasetsApi.delete(datasetId)
      navigate('/datasets')
    } catch (err) {
      setDeleting(false)
      setDeleteError(handleDatasetError(err).message)
    }
  }

  const handleAskQuestion = () => {
    if (!datasetId) return
    navigate(`/datasets/${datasetId}/analysis`)
  }

  const handlePreviewPageChange = (page: number) => {
    setPreviewPage(page)
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-2">
          <Skeleton className="w-48 h-6" />
          <Skeleton className="w-64 h-4" />
        </div>
        <Skeleton className="w-1/3 h-10" />
        <SkeletonTable rows={5} columns={4} />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorState
        title="Unable to load dataset"
        description="Please check your connection and try again."
        error={error}
        onRetry={loadData}
      />
    )
  }

  if (!dataset || !preview) {
    return (
      <ErrorState
        title="Dataset not found"
        description="The requested dataset does not exist or you do not have access to it."
      />
    )
  }

  const schemaData = profile?.schema as Record<string, unknown> | undefined
  const columnNames = preview.columns
  const totalRows = preview.total_rows
  const hasData = totalRows > 0
  const pageSize = preview.page_size > 0 ? preview.page_size : 25
  const hasNextPage = previewPage * pageSize < totalRows

  const latestConversation = [...conversationHistory]
    .filter((item) => item.dataset_id === dataset.id)
    .sort((a, b) => {
      const aTime = new Date(a.updated_at ?? a.created_at).getTime()
      const bTime = new Date(b.updated_at ?? b.created_at).getTime()
      return bTime - aTime
    })[0]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-text">{dataset.name}</h1>
          <p className="text-text-muted truncate max-w-md">
            {dataset.original_filename}
          </p>
        </div>
        <div className="flex flex-col gap-2">
          <Button
            type="button"
            onClick={handleAskQuestion}
            className="flex-1"
          >
            <CheckCircle2 className="w-4 h-4 mr-2" />
            Ask a question
          </Button>
          <DropdownMenu open={menuOpen} onOpenChange={setMenuOpen}>
            <DropdownMenuTrigger asChild>
              <Button type="button" variant="danger" size="sm">
                <Trash2 className="w-4 h-4 mr-2" />
                Delete
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem
                onSelect={() => {
                  setMenuOpen(false)
                  setDeleteError(null)
                  setDeleteOpen(true)
                }}
              >
                Delete dataset
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>

      {/* Metadata */}
      <Card>
        <div className="p-4">
          <div className="grid gap-4 md:grid-cols-4">
            <div className="p-3 rounded-md bg-surface-muted border border-border">
              <p className="text-xs text-text-muted">File name</p>
              <p className="text-sm font-medium text-text truncate">
                {dataset.original_filename}
              </p>
            </div>
            <div className="p-3 rounded-md bg-surface-muted border border-border">
              <p className="text-xs text-text-muted">File size</p>
              <p className="text-sm font-medium text-text tabular-nums text-right">
                {formatFileSize(dataset.file_size_bytes)}
              </p>
            </div>
            <div className="p-3 rounded-md bg-surface-muted border border-border">
              <p className="text-xs text-text-muted">Rows</p>
              <p className="text-sm font-medium text-text tabular-nums text-right">
                {dataset.row_count ?? '—'}
              </p>
            </div>
            <div className="p-3 rounded-md bg-surface-muted border border-border">
              <p className="text-xs text-text-muted">Columns</p>
              <p className="text-sm font-medium text-text tabular-nums text-right">
                {dataset.column_count ?? '—'}
              </p>
            </div>
            <div className="p-3 rounded-md bg-surface-muted border border-border">
              <p className="text-xs text-text-muted">Status</p>
              <StatusIndicator
                status={datasetStatusToIndicator(dataset.status)}
                label={dataset.status}
              />
            </div>
            <div className="p-3 rounded-md bg-surface-muted border border-border">
              <p className="text-xs text-text-muted">Uploaded</p>
              <p className="text-sm font-medium text-text">
                {formatDate(dataset.created_at)}
              </p>
            </div>
            <div className="p-3 rounded-md bg-surface-muted border border-border">
              <p className="text-xs text-text-muted">SHA-256</p>
              <p className="text-xs font-mono text-text-muted truncate max-w-xs">
                {dataset.sha256 ?? '—'}
              </p>
            </div>
          </div>
        </div>
      </Card>

      {/* Tabs */}
      <Tabs defaultValue="overview">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="overview" className="px-4 py-2">
            Overview
          </TabsTrigger>
          <TabsTrigger value="preview" className="px-4 py-2">
            Data preview
          </TabsTrigger>
          <TabsTrigger value="columns" className="px-4 py-2">
            Columns
          </TabsTrigger>
        </TabsList>

        {/* Overview tab */}
        <TabsContent value="overview" className="mt-4">
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <div className="p-4">
                <h2 className="text-sm font-semibold text-text mb-4">
                  Overview
                </h2>
                <div className="space-y-3">
                  <div className="flex justify-between items-start gap-3">
                    <p className="text-sm text-text-muted">Dataset name</p>
                    <p className="text-sm font-medium text-text truncate text-right">
                      {dataset.name}
                    </p>
                  </div>
                  <div className="flex justify-between items-start gap-3">
                    <p className="text-sm text-text-muted">Original file</p>
                    <p className="text-sm font-medium text-text truncate text-right">
                      {dataset.original_filename}
                    </p>
                  </div>
                  <div className="flex justify-between items-start">
                    <p className="text-sm text-text-muted">Rows</p>
                    <p className="text-sm font-medium text-text tabular-nums text-right">
                      {dataset.row_count ?? '—'}
                    </p>
                  </div>
                  <div className="flex justify-between items-start">
                    <p className="text-sm text-text-muted">Columns</p>
                    <p className="text-sm font-medium text-text tabular-nums text-right">
                      {dataset.column_count ?? '—'}
                    </p>
                  </div>
                  <div className="flex justify-between items-start">
                    <p className="text-sm text-text-muted">File size</p>
                    <p className="text-sm font-medium text-text tabular-nums text-right">
                      {formatFileSize(dataset.file_size_bytes)}
                    </p>
                  </div>
                  <div className="flex justify-between items-start">
                    <p className="text-sm text-text-muted">Status</p>
                    <StatusIndicator
                      status={datasetStatusToIndicator(dataset.status)}
                      label={dataset.status}
                    />
                  </div>
                </div>
              </div>
            </Card>
            <Card>
              <div className="p-4">
                <h2 className="text-sm font-semibold text-text mb-4">
                  Verification
                </h2>
                <p className="text-xs text-text-muted mb-3">
                  Independent verification status of analyses on this dataset.
                </p>
                {latestConversation ? (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusIndicator
                        status={runStatusToIndicator(
                          latestConversation.analysis_status
                        )}
                        label={latestConversation.analysis_status ?? 'no analysis'}
                      />
                      <span className="text-xs text-text-muted">
                        Latest: {latestConversation.title || 'Untitled analysis'}
                      </span>
                    </div>
                    {latestConversation.analysis_question && (
                      <p className="text-xs text-text-muted truncate">
                        {latestConversation.analysis_question}
                      </p>
                    )}
                    <Button asChild variant="outline" size="sm">
                      <Link
                        to={`/datasets/${dataset.id}/analysis?conversation=${latestConversation.id}`}
                      >
                        Open latest analysis
                      </Link>
                    </Button>
                  </div>
                ) : (
                  <div className="flex items-center gap-2">
                    <StatusIndicator status="unverified" label="No analyses" />
                    <span className="text-xs text-text-muted">
                      No analysis runs yet. Uploaded data has not been analysed.
                    </span>
                  </div>
                )}
              </div>
            </Card>
          </div>
        </TabsContent>

        {/* Data preview tab */}
        <TabsContent value="preview" className="mt-4">
          <Card>
            <div className="p-4">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold text-text">
                  Data preview
                </h2>
                <p className="text-xs text-text-muted">
                  Showing {preview.rows.length} of {totalRows} rows
                </p>
              </div>
              {hasData ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr>
                        {columnNames.map((col) => (
                          <th
                            key={col}
                            scope="col"
                            className="pb-3 font-medium text-text-muted"
                          >
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {preview.rows.map((row, rowIdx) => (
                        <tr
                          key={rowIdx}
                          className="border-t border-border"
                        >
                          {row.map((cell, cellIdx) => {
                            const isNum = isNumeric(cell)
                            return (
                              <td
                                key={cellIdx}
                                className="py-3 text-text max-w-[200px] truncate"
                                title={cell}
                              >
                                {isNum ? (
                                  <span className="text-right tabular-nums block">
                                    {cell}
                                  </span>
                                ) : (
                                  cell
                                )}
                              </td>
                            )
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="p-8 text-center text-text-muted">
                  No rows to display.
                </div>
              )}
              {hasData && (
                <div className="mt-4 flex items-center justify-between">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      handlePreviewPageChange(Math.max(1, previewPage - 1))
                    }
                    disabled={previewPage <= 1}
                  >
                    Previous
                  </Button>
                  <span className="text-xs text-text-muted">
                    Page {preview.page}
                  </span>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => handlePreviewPageChange(previewPage + 1)}
                    disabled={!hasNextPage}
                  >
                    Next
                  </Button>
                </div>
              )}
            </div>
          </Card>
        </TabsContent>

        {/* Columns tab */}
        <TabsContent value="columns" className="mt-4">
          <Card>
            <div className="p-4">
              <h2 className="text-sm font-semibold text-text mb-4">Columns</h2>
              <p className="text-xs text-text-muted mb-4">
                Column details inferred from the dataset.
              </p>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr>
                      <th scope="col" className="pb-3 font-medium text-text-muted">
                        Name
                      </th>
                      <th scope="col" className="pb-3 font-medium text-text-muted">
                        Type
                      </th>
                      <th scope="col" className="pb-3 font-medium text-text-muted text-right">
                        Missing
                      </th>
                      <th scope="col" className="pb-3 font-medium text-text-muted text-right">
                        Unique
                      </th>
                      <th scope="col" className="pb-3 font-medium text-text-muted">
                        Sample
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {columnNames.map((col, idx) => {
                      const sampleCell =
                        preview.rows.length > 0
                          ? preview.rows[0][idx] ?? ''
                          : ''
                      const stats = getColumnProfileStats(profile, col)
                      const inferredType =
                        stats.inferredType ??
                        String(schemaData?.[col] ?? 'text')
                      const missingDisplay =
                        stats.missingCount !== undefined
                          ? stats.missingPercentage !== undefined &&
                            stats.missingPercentage > 0
                            ? `${stats.missingCount} (${stats.missingPercentage}%)`
                            : String(stats.missingCount)
                          : '—'
                      const samplesDisplay =
                        stats.samples && stats.samples.length > 0
                          ? truncateValue(stats.samples.join(', '))
                          : sampleCell
                            ? truncateValue(String(sampleCell))
                            : '—'
                      return (
                        <tr key={col} className="border-t border-border">
                          <td className="py-3 text-text font-medium truncate max-w-xs">
                            {col}
                          </td>
                          <td className="py-3 text-text-muted">
                            <Badge variant="outline" className="text-xs">
                              {inferredType}
                            </Badge>
                          </td>
                          <td className="py-3 text-text-muted text-right tabular-nums">
                            {missingDisplay}
                          </td>
                          <td className="py-3 text-text-muted text-right tabular-nums">
                            {stats.uniqueCount !== undefined
                              ? String(stats.uniqueCount)
                              : '—'}
                          </td>
                          <td
                            className="py-3 text-text-muted truncate max-w-xs"
                            title={samplesDisplay}
                          >
                            {samplesDisplay}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Delete confirmation dialog */}
      <Dialog
        open={deleteOpen}
        onOpenChange={(open) => {
          setDeleteOpen(open)
          if (!open) setDeleteError(null)
        }}
        title="Delete dataset"
        description="This will permanently delete the dataset and its file. This action cannot be undone."
        footer={
          <>
            <Button
              type="button"
              variant="ghost"
              onClick={() => setDeleteOpen(false)}
              disabled={deleting}
            >
              Cancel
            </Button>
            <Button
              type="button"
              variant="danger"
              onClick={handleDelete}
              disabled={deleting}
            >
              {deleting ? 'Deleting…' : 'Delete'}
            </Button>
          </>
        }
      >
        <p className="text-sm text-text-muted">
          Are you sure you want to delete{' '}
          <span className="font-medium text-text">{dataset.name}</span>?
        </p>
        {deleteError && (
          <p className="mt-3 rounded-md border border-danger bg-danger-soft px-3 py-2 text-xs text-danger">
            {deleteError}
          </p>
        )}
      </Dialog>
    </div>
  )
}
