import { useState, useCallback, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  datasetsApi,
  handleDatasetError,
  type DatasetDetail,
  type DatasetPreviewResponse,
  type DatasetProfileResponse,
} from '../api/datasets'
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

function escapeHtml(text: string): string {
  const div = document.createElement('div')
  div.textContent = text
  return div.innerHTML
}

function truncateValue(value: string, maxLen = 40): string {
  if (value.length <= maxLen) return value
  return `${value.slice(0, maxLen)}…`
}

function isNumeric(value: string): boolean {
  return /^-?\d+(\.\d+)?$/.test(value.trim())
}

export default function DatasetDetail() {
  const { datasetId } = useParams()
  const navigate = useNavigate()
  const [dataset, setDataset] = useState<DatasetDetail | null>(null)
  const [preview, setPreview] = useState<DatasetPreviewResponse | null>(null)
  const [profile, setProfile] = useState<DatasetProfileResponse | null>(null)
  const [previewPage, setPreviewPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const loadData = useCallback(async () => {
    if (!datasetId) return
    setLoading(true)
    setError(null)
    try {
      // async-parallel: fetch detail, preview, and profile concurrently
      const [detail, previewData, profileData] = await Promise.all([
        datasetsApi.get(datasetId),
        datasetsApi.preview(datasetId, previewPage, 25),
        datasetsApi.profile(datasetId),
      ])
      setDataset(detail)
      setPreview(previewData)
      setProfile(profileData)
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
    try {
      await datasetsApi.delete(datasetId)
      navigate('/datasets')
    } catch (err) {
      setDeleting(false)
      setError(handleDatasetError(err).message)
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

  const profileData = profile?.profile as Record<string, unknown> | undefined
  const schemaData = profile?.schema as Record<string, unknown> | undefined
  const columnNames = preview.columns
  const totalRows = preview.total_rows
  const hasData = totalRows > 0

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
            onClick={handleAskQuestion}
            className="flex-1"
          >
            <CheckCircle2 className="w-4 h-4 mr-2" />
            Ask a question
          </Button>
          <DropdownMenu open={deleteOpen} onOpenChange={setDeleteOpen}>
            <DropdownMenuTrigger asChild>
              <Button variant="danger" size="sm">
                <Trash2 className="w-4 h-4 mr-2" />
                Delete
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start">
              <DropdownMenuItem onClick={() => setDeleteOpen(true)}>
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
                {escapeHtml(dataset.original_filename)}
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
                status={
                  dataset.status === 'uploaded'
                    ? 'ok'
                    : (dataset.status as StatusIndicatorProps['status'])
                }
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
                  <div className="flex justify-between items-start">
                    <p className="text-sm text-text-muted">Dataset name</p>
                    <p className="text-sm font-medium text-text truncate">
                      {escapeHtml(dataset.name)}
                    </p>
                  </div>
                  <div className="flex justify-between items-start">
                    <p className="text-sm text-text-muted">Original file</p>
                    <p className="text-sm font-medium text-text truncate">
                      {escapeHtml(dataset.original_filename)}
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
                      status={
                        dataset.status === 'uploaded'
                          ? 'ok'
                          : (dataset.status as StatusIndicatorProps['status'])
                      }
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
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <StatusIndicator status="unverified" label="No analyses" />
                    <span className="text-xs text-text-muted">
                      No analysis runs yet. Uploaded data has not been analysed.
                    </span>
                  </div>
                </div>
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
                            {escapeHtml(col)}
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
                                title={escapeHtml(cell)}
                              >
                                {isNum ? (
                                  <span className="text-right tabular-nums block">
                                    {escapeHtml(cell)}
                                  </span>
                                ) : (
                                  escapeHtml(cell)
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
                  <button
                    type="button"
                    onClick={() => handlePreviewPageChange(Math.max(1, previewPage - 1))}
                    disabled={previewPage <= 1}
                    className="inline-flex items-center justify-center rounded-md border border-border bg-surface px-3 py-1.5 text-sm font-medium text-text hover:bg-surface-muted transition-colors disabled:opacity-50 disabled:pointer-events-none"
                  >
                    Previous
                  </button>
                  <span className="text-xs text-text-muted">
                    Page {previewPage}
                  </span>
                  <button
                    type="button"
                    onClick={() => handlePreviewPageChange(previewPage + 1)}
                    disabled={preview.rows.length < 25}
                    className="inline-flex items-center justify-center rounded-md border border-border bg-surface px-3 py-1.5 text-sm font-medium text-text hover:bg-surface-muted transition-colors disabled:opacity-50 disabled:pointer-events-none"
                  >
                    Next
                  </button>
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
                      return (
                        <tr key={col} className="border-t border-border">
                          <td className="py-3 text-text font-medium truncate max-w-xs">
                            {escapeHtml(col)}
                          </td>
                          <td className="py-3 text-text-muted">
                            <Badge variant="outline" className="text-xs">
                              {String(schemaData?.[col] ?? 'text')}
                            </Badge>
                          </td>
                          <td className="py-3 text-text-muted text-right tabular-nums">
                            {profileData?.[col] != null
                              ? String(profileData[col])
                              : '—'}
                          </td>
                          <td className="py-3 text-text-muted text-right tabular-nums">
                            {profileData?.[col] != null
                              ? String(profileData[col])
                              : '—'}
                          </td>
                          <td className="py-3 text-text-muted truncate max-w-xs">
                            {escapeHtml(truncateValue(String(sampleCell)))}
                          </td>
                        </tr>
                      )})}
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
        onOpenChange={setDeleteOpen}
        title="Delete dataset"
        description="This will permanently delete the dataset and its file. This action cannot be undone."
      >
        <p className="text-sm text-text-muted">
          Are you sure you want to delete
          <span className="font-medium">{escapeHtml(dataset.name)}</span>?
        </p>
        <div className="px-6 py-3 flex justify-end space-x-2">
          <button
            onClick={() => setDeleteOpen(false)}
            className="inline-flex items-center justify-center rounded-md border border-border bg-surface px-4 py-2 text-sm font-medium text-text hover:bg-surface-muted transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleDelete}
            disabled={deleting}
            className="inline-flex items-center justify-center rounded-md border border-transparent bg-danger px-4 py-2 text-sm font-medium text-danger-soft hover:bg-danger-hover transition-colors disabled:opacity-50"
          >
            {deleting ? 'Deleting…' : 'Delete'}
          </button>
        </div>
      </Dialog>
    </div>
  )
}
