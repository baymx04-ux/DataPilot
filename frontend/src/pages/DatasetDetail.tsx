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
import { Tabs, TabsList, TabsTrigger, TabsContent } from '../components/ui/tabs'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton, SkeletonTable } from '../components/ui/skeleton'
import { StatusIndicator } from '../components/ui/status-indicator'
import {
  AlertCircle,
  ChevronLeft,
  MessageSquare,
  Trash2,
} from 'lucide-react'
import {
  formatDate,
  formatDateTime,
  formatFileSize,
  formatNumber,
} from '../lib/format'
import { getStatusDisplay } from '../lib/status'

const PREVIEW_PAGE_SIZE = 25

interface ColumnProfileStats {
  inferredType?: string
  missingCount?: number
  missingPercentage?: number
  uniqueCount?: number
  samples?: string[]
}

interface DatasetProfileInfo {
  rowCount?: number
  columnCount?: number
  duplicateRowCount?: number
  columns: Record<string, ColumnProfileStats>
}

function parseColumnStats(raw: unknown): ColumnProfileStats {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return {}
  const stats = raw as Record<string, unknown>
  return {
    inferredType:
      typeof stats.inferred_type === 'string' ? stats.inferred_type : undefined,
    missingCount:
      typeof stats.missing_count === 'number' ? stats.missing_count : undefined,
    missingPercentage:
      typeof stats.missing_percentage === 'number'
        ? stats.missing_percentage
        : undefined,
    uniqueCount:
      typeof stats.unique_count === 'number' ? stats.unique_count : undefined,
    samples: Array.isArray(stats.samples)
      ? stats.samples.map((value) => String(value))
      : undefined,
  }
}

function getProfileInfo(
  profileResponse: DatasetProfileResponse | null
): DatasetProfileInfo {
  const raw = profileResponse?.profile
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return { columns: {} }
  }
  const root = raw as Record<string, unknown>
  const columns: Record<string, ColumnProfileStats> = {}

  if (
    root.columns &&
    typeof root.columns === 'object' &&
    !Array.isArray(root.columns)
  ) {
    for (const [name, entry] of Object.entries(
      root.columns as Record<string, unknown>
    )) {
      columns[name] = parseColumnStats(entry)
    }
  }

  return {
    rowCount: typeof root.row_count === 'number' ? root.row_count : undefined,
    columnCount:
      typeof root.column_count === 'number' ? root.column_count : undefined,
    duplicateRowCount:
      typeof root.duplicate_row_count === 'number'
        ? root.duplicate_row_count
        : undefined,
    columns,
  }
}

function getColumnStats(
  profileResponse: DatasetProfileResponse | null,
  column: string
): ColumnProfileStats {
  const info = getProfileInfo(profileResponse)
  const fromColumns = info.columns[column]
  if (fromColumns && Object.keys(fromColumns).length > 0) return fromColumns

  // Legacy profile shapes: { column: string[] } or { column: { samples: [] } }
  const root = profileResponse?.profile as Record<string, unknown> | null
  if (!root || typeof root !== 'object') return {}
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

function truncateValue(value: string, maxLen = 40): string {
  if (value.length <= maxLen) return value
  return `${value.slice(0, maxLen)}…`
}

function isNumeric(value: string): boolean {
  return /^-?\d+(\.\d+)?$/.test(value.trim())
}

function humanizeType(type: string): string {
  const normalized = type.trim().toLowerCase()
  switch (normalized) {
    case 'integer':
      return 'Integer'
    case 'number':
      return 'Number'
    case 'boolean':
      return 'Boolean'
    case 'text':
    case 'string':
      return 'Text'
    default:
      return normalized ? normalized[0].toUpperCase() + normalized.slice(1) : '—'
  }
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
  const [previewLoading, setPreviewLoading] = useState(false)
  const [previewError, setPreviewError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)

  const loadData = useCallback(async () => {
    if (!datasetId) return
    setLoading(true)
    setError(null)
    setPreviewError(null)
    try {
      const [detail, previewData, profileData, historyItems] =
        await Promise.all([
          datasetsApi.get(datasetId),
          datasetsApi.preview(datasetId, 1, PREVIEW_PAGE_SIZE),
          datasetsApi.profile(datasetId),
          conversationHistoryApi.list(),
        ])
      setDataset(detail)
      setPreview(previewData)
      setProfile(profileData)
      setConversationHistory(historyItems)
      setPreviewPage(previewData.page || 1)
    } catch (err) {
      setError(handleDatasetError(err).message)
    } finally {
      setLoading(false)
    }
  }, [datasetId])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const loadPreviewPage = useCallback(
    async (page: number) => {
      if (!datasetId) return
      setPreviewLoading(true)
      setPreviewError(null)
      try {
        const data = await datasetsApi.preview(
          datasetId,
          page,
          PREVIEW_PAGE_SIZE
        )
        setPreview(data)
        setPreviewPage(data.page || page)
      } catch (err) {
        setPreviewError(handleDatasetError(err).message)
      } finally {
        setPreviewLoading(false)
      }
    },
    [datasetId]
  )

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

  if (loading) {
    return (
      <div className="space-y-6" role="status" aria-label="Loading dataset">
        <div className="flex items-center gap-2">
          <Skeleton className="h-5 w-32" />
        </div>
        <div className="space-y-2">
          <Skeleton className="h-8 w-64" />
          <Skeleton className="h-4 w-48" />
        </div>
        <Skeleton className="h-10 w-full max-w-md" />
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
  const profileInfo = getProfileInfo(profile)
  const columnNames = preview.columns
  const totalRows = preview.total_rows
  const hasData = totalRows > 0
  const pageSize = preview.page_size > 0 ? preview.page_size : PREVIEW_PAGE_SIZE
  const totalPages = Math.max(1, Math.ceil(totalRows / pageSize))
  const hasNextPage = previewPage * pageSize < totalRows
  const datasetStatus = getStatusDisplay(dataset.status)

  const resolveColumnType = (column: string): string => {
    const stats = getColumnStats(profile, column)
    if (stats.inferredType) return stats.inferredType
    const schemaType = schemaData?.[column]
    return typeof schemaType === 'string' ? schemaType : 'text'
  }

  const previewColumnTypes = columnNames.map((column) => resolveColumnType(column))
  const previewColumnIsNumeric = previewColumnTypes.map((type, index) =>
    ['integer', 'number'].includes(type.toLowerCase()) ||
    (preview.rows.length > 0 &&
      preview.rows.every(
        (row) => !row[index] || isNumeric(row[index] ?? '')
      ))
  )

  const totalMissing = Object.values(profileInfo.columns).reduce(
    (sum, stats) => sum + (stats.missingCount ?? 0),
    0
  )
  const rowCount = profileInfo.rowCount ?? dataset.row_count ?? totalRows
  const columnCount =
    profileInfo.columnCount ?? dataset.column_count ?? columnNames.length
  const totalCells = rowCount * columnCount
  const missingDisplay =
    totalCells > 0 && Object.keys(profileInfo.columns).length > 0
      ? `${formatNumber(totalMissing)} (${(
          (totalMissing / totalCells) *
          100
        ).toFixed(1)}%)`
      : formatNumber(totalMissing)

  const typeCounts = new Map<string, number>()
  columnNames.forEach((column) => {
    const type = humanizeType(resolveColumnType(column))
    typeCounts.set(type, (typeCounts.get(type) ?? 0) + 1)
  })
  const typeSummary =
    typeCounts.size > 0
      ? Array.from(typeCounts.entries())
          .map(([type, count]) => `${count} ${type}`)
          .join(', ')
      : '—'

  const latestConversation = [...conversationHistory]
    .filter((item) => item.dataset_id === dataset.id)
    .sort((a, b) => {
      const aTime = new Date(a.updated_at ?? a.created_at).getTime()
      const bTime = new Date(b.updated_at ?? b.created_at).getTime()
      return bTime - aTime
    })[0]
  const latestStatus = getStatusDisplay(
    latestConversation?.analysis_status ?? null
  )

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0">
          <Link
            to="/datasets"
            className="mb-2 inline-flex items-center gap-1 rounded text-xs font-medium text-text-muted hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
          >
            <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Datasets
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="break-words text-2xl font-semibold text-text">
              {dataset.name}
            </h1>
            <StatusIndicator
              status={datasetStatus.status}
              label={datasetStatus.label}
            />
          </div>
          <p className="mt-1 break-all text-sm text-text-muted">
            {dataset.original_filename}
          </p>
          <p className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-text-secondary">
            <span>{formatFileSize(dataset.file_size_bytes)}</span>
            <span aria-hidden="true">·</span>
            <span>{formatNumber(dataset.row_count)} rows</span>
            <span aria-hidden="true">·</span>
            <span>{formatNumber(dataset.column_count)} columns</span>
            <span aria-hidden="true">·</span>
            <span>Uploaded {formatDate(dataset.created_at)}</span>
          </p>
        </div>
        <div className="flex shrink-0 flex-wrap items-center gap-2">
          <Button type="button" onClick={handleAskQuestion}>
            <MessageSquare className="mr-2 h-4 w-4" aria-hidden="true" />
            Ask a question
          </Button>
          <Button
            type="button"
            variant="outline"
            onClick={() => {
              setDeleteError(null)
              setDeleteOpen(true)
            }}
            className="border-danger/40 text-danger hover:bg-danger-soft hover:text-danger"
          >
            <Trash2 className="mr-2 h-4 w-4" aria-hidden="true" />
            Delete
          </Button>
        </div>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="overview">
        <TabsList className="grid w-full grid-cols-3 sm:inline-grid sm:w-auto">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="preview">Data preview</TabsTrigger>
          <TabsTrigger value="columns">Columns</TabsTrigger>
        </TabsList>

        {/* Overview tab */}
        <TabsContent value="overview" className="mt-4 space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <div className="p-4 sm:p-5">
                <h2 className="mb-4 text-sm font-semibold text-text">
                  Dataset details
                </h2>
                <dl className="space-y-3">
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">Original file</dt>
                    <dd className="min-w-0 break-all text-right text-sm font-medium text-text">
                      {dataset.original_filename}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">Dataset ID</dt>
                    <dd
                      className="max-w-[60%] truncate text-right font-mono text-xs text-text-secondary"
                      title={dataset.id}
                    >
                      {dataset.id}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">Uploaded</dt>
                    <dd className="text-right text-sm font-medium text-text">
                      {formatDateTime(dataset.created_at)}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">SHA-256</dt>
                    <dd
                      className="max-w-[60%] truncate text-right font-mono text-xs text-text-secondary"
                      title={dataset.sha256 ?? undefined}
                    >
                      {dataset.sha256 ?? '—'}
                    </dd>
                  </div>
                </dl>
              </div>
            </Card>

            <Card>
              <div className="p-4 sm:p-5">
                <h2 className="mb-4 text-sm font-semibold text-text">
                  Data quality
                </h2>
                <dl className="space-y-3">
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">Rows</dt>
                    <dd className="text-right text-sm font-medium tabular-nums text-text">
                      {formatNumber(rowCount)}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">Columns</dt>
                    <dd className="text-right text-sm font-medium tabular-nums text-text">
                      {formatNumber(columnCount)}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">Missing cells</dt>
                    <dd className="text-right text-sm font-medium tabular-nums text-text">
                      {missingDisplay}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">Duplicate rows</dt>
                    <dd className="text-right text-sm font-medium tabular-nums text-text">
                      {formatNumber(profileInfo.duplicateRowCount)}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-4">
                    <dt className="text-sm text-text-muted">Detected types</dt>
                    <dd className="max-w-[60%] text-right text-sm font-medium text-text">
                      {typeSummary}
                    </dd>
                  </div>
                </dl>
                <p className="mt-3 text-xs text-text-muted">
                  Data types are inferred from sample values and are not
                  confirmed.
                </p>
              </div>
            </Card>
          </div>

          <Card>
            <div className="p-4 sm:p-5">
              <h2 className="mb-1 text-sm font-semibold text-text">
                Latest analysis
              </h2>
              <p className="mb-4 text-xs text-text-muted">
                The most recent analysis run on this dataset and its status.
              </p>
              {latestConversation ? (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusIndicator
                      status={latestStatus.status}
                      label={latestStatus.label}
                    />
                    <span className="text-sm font-medium text-text">
                      {latestConversation.title || 'Untitled analysis'}
                    </span>
                  </div>
                  {latestConversation.analysis_question && (
                    <p className="text-sm text-text-secondary">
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
                <div className="flex items-start gap-2">
                  <StatusIndicator
                    status={latestStatus.status}
                    label={latestStatus.label}
                  />
                  <span className="text-sm text-text-secondary">
                    No analysis has been run on this dataset yet.
                  </span>
                </div>
              )}
            </div>
          </Card>
        </TabsContent>

        {/* Data preview tab */}
        <TabsContent value="preview" className="mt-4">
          <Card>
            <div className="p-4 sm:p-5">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-text">
                  Data preview
                </h2>
                <p className="text-xs text-text-muted">
                  Showing {formatNumber(preview.rows.length)} of{' '}
                  {formatNumber(totalRows)} rows
                </p>
              </div>
              {hasData ? (
                <div
                  className={`overflow-x-auto transition-opacity ${
                    previewLoading ? 'opacity-60' : ''
                  }`}
                  aria-busy={previewLoading}
                >
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr>
                        {columnNames.map((col, colIdx) => (
                          <th
                            key={col}
                            scope="col"
                            className={`pb-3 font-medium text-text-muted ${
                              previewColumnIsNumeric[colIdx]
                                ? 'text-right'
                                : ''
                            }`}
                          >
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {preview.rows.map((row, rowIdx) => (
                        <tr key={rowIdx} className="border-t border-border">
                          {row.map((cell, cellIdx) => (
                            <td
                              key={cellIdx}
                              className={`max-w-[220px] truncate py-3 text-text ${
                                previewColumnIsNumeric[cellIdx]
                                  ? 'text-right tabular-nums'
                                  : ''
                              }`}
                              title={cell}
                            >
                              {cell || '—'}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="p-8 text-center text-sm text-text-muted">
                  No rows to display.
                </div>
              )}

              {previewError && (
                <div
                  role="alert"
                  className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-md border border-danger bg-danger-soft p-3"
                >
                  <div className="flex items-start gap-2">
                    <AlertCircle
                      className="mt-0.5 h-4 w-4 shrink-0 text-danger"
                      aria-hidden="true"
                    />
                    <p className="text-sm text-danger">{previewError}</p>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void loadPreviewPage(previewPage)}
                  >
                    Retry
                  </Button>
                </div>
              )}

              {hasData && (
                <div className="mt-4 flex items-center justify-between gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void loadPreviewPage(previewPage - 1)}
                    disabled={previewPage <= 1 || previewLoading}
                  >
                    Previous
                  </Button>
                  <span
                    className="text-xs text-text-muted"
                    aria-live="polite"
                  >
                    {previewLoading
                      ? 'Loading page…'
                      : `Page ${previewPage} of ${totalPages}`}
                  </span>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void loadPreviewPage(previewPage + 1)}
                    disabled={!hasNextPage || previewLoading}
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
            <div className="p-4 sm:p-5">
              <h2 className="mb-1 text-sm font-semibold text-text">Columns</h2>
              <p className="mb-4 text-xs text-text-muted">
                Column details inferred from the dataset. Types are inferred
                from sample values and are not confirmed.
              </p>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr>
                      <th
                        scope="col"
                        className="pb-3 font-medium text-text-muted"
                      >
                        Name
                      </th>
                      <th
                        scope="col"
                        className="pb-3 font-medium text-text-muted"
                      >
                        Type
                      </th>
                      <th
                        scope="col"
                        className="pb-3 text-right font-medium text-text-muted"
                      >
                        Missing
                      </th>
                      <th
                        scope="col"
                        className="pb-3 text-right font-medium text-text-muted"
                      >
                        Unique
                      </th>
                      <th
                        scope="col"
                        className="pb-3 pl-3 font-medium text-text-muted"
                      >
                        Samples
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {columnNames.map((col, idx) => {
                      const firstRowValue =
                        preview.rows.length > 0
                          ? preview.rows[0][idx] ?? ''
                          : ''
                      const stats = getColumnStats(profile, col)
                      const inferredType = resolveColumnType(col)
                      const missingDisplay =
                        stats.missingCount !== undefined
                          ? stats.missingPercentage !== undefined &&
                            stats.missingPercentage > 0
                            ? `${formatNumber(stats.missingCount)} (${stats.missingPercentage}%)`
                            : formatNumber(stats.missingCount)
                          : '—'
                      const samples = stats.samples ?? []
                      const hasProfileSamples = samples.length > 0
                      const samplesDisplay = hasProfileSamples
                        ? truncateValue(samples.join(', '))
                        : firstRowValue
                          ? truncateValue(String(firstRowValue))
                          : '—'
                      const samplesTitle = hasProfileSamples
                        ? `Sample values: ${samples.join(', ')}`
                        : firstRowValue
                          ? `First row value: ${firstRowValue}`
                          : undefined
                      return (
                        <tr key={col} className="border-t border-border">
                          <td className="max-w-xs truncate py-3 pr-3 font-medium text-text">
                            {col}
                          </td>
                          <td className="py-3">
                            <Badge
                              variant="outline"
                              className="text-xs"
                              title="Inferred from sample values"
                            >
                              {humanizeType(inferredType)}
                            </Badge>
                          </td>
                          <td className="whitespace-nowrap py-3 text-right tabular-nums text-text-muted">
                            {missingDisplay}
                          </td>
                          <td className="py-3 text-right tabular-nums text-text-muted">
                            {stats.uniqueCount !== undefined
                              ? formatNumber(stats.uniqueCount)
                              : '—'}
                          </td>
                          <td
                            className="max-w-xs truncate py-3 pl-3 text-text-muted"
                            title={samplesTitle}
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
        description="This permanently deletes the dataset and its stored file. This action cannot be undone."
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
              onClick={() => void handleDelete()}
              disabled={deleting}
            >
              {deleting ? 'Deleting…' : 'Delete dataset'}
            </Button>
          </>
        }
      >
        <p className="text-sm text-text-secondary">
          Are you sure you want to delete{' '}
          <span className="font-medium text-text">{dataset.name}</span>?
        </p>
        {deleteError && (
          <p
            role="alert"
            className="mt-3 rounded-md border border-danger bg-danger-soft px-3 py-2 text-xs text-danger"
          >
            {deleteError}
          </p>
        )}
      </Dialog>
    </div>
  )
}
