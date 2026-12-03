import { useState, useCallback, useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import {
  datasetsApi,
  handleDatasetError,
  type DatasetListItem,
} from '../api/datasets'
import {
  conversationsApi,
  type ConversationRead,
} from '../api/conversations'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { EmptyDatasetState } from '../components/ui/empty-state'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton, SkeletonTable } from '../components/ui/skeleton'
import { Database, Clock } from 'lucide-react'

function formatDate(isoString: string): string {
  return new Date(isoString).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

function formatNumber(value: number | null): string {
  if (value === null || value === undefined) return '—'
  return new Intl.NumberFormat().format(value)
}

function truncateId(id: string): string {
  return id.length > 8 ? `${id.slice(0, 8)}…` : id
}

export default function Dashboard() {
  const [datasets, setDatasets] = useState<DatasetListItem[] | null>(null)
  const [conversations, setConversations] = useState<ConversationRead[] | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      // async-parallel: fetch independent resources concurrently
      const [datasetsResponse, conversationsList] = await Promise.all([
        datasetsApi.list(),
        conversationsApi.list(),
      ])
      setDatasets(datasetsResponse.items)
      setConversations(conversationsList)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleUpload = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const formData = new FormData(event.currentTarget)
    const file = formData.get('file') as File | null
    if (!file) return

    setUploading(true)
    setUploadError(null)
    setUploadSuccess(null)
    try {
      await datasetsApi.upload(file)
      setUploadSuccess('Uploaded successfully')
      await loadData()
    } catch (err) {
      setUploadError(handleDatasetError(err).message)
    } finally {
      setUploading(false)
    }
  }

  const datasetCount = datasets?.length ?? 0
  const analysisCount = conversations?.length ?? 0
  const hasData = datasetCount > 0 || analysisCount > 0

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-2">
          <Skeleton className="w-48 h-6" />
          <Skeleton className="w-64 h-4" />
        </div>
        <Skeleton className="w-1/3 h-10" />
        <SkeletonTable rows={3} columns={4} />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorState
        title="Unable to load dashboard"
        description="Please check your connection and try again."
        error={error}
        onRetry={loadData}
      />
    )
  }

  return (
    <div className="space-y-6">
      {/* Page heading */}
      <div>
        <h1 className="text-2xl font-semibold text-text">Overview</h1>
        <p className="text-text-muted">
          Your datasets and recent analysis in one place.
        </p>
      </div>

      {/* Upload CSV primary action */}
      <Card>
        <div className="p-6">
          <div className="flex items-center justify-between gap-4 md:flex-row flex-col">
            <div>
              <h2 className="text-sm font-semibold text-text">Upload CSV</h2>
              <p className="text-xs text-text-muted">
                Upload a CSV file to start analysing your data.
              </p>
            </div>
            <form onSubmit={handleUpload} className="flex items-end gap-2">
              <input
                id="dataset-file-input"
                type="file"
                name="file"
                accept=".csv"
                required
                className="block w-full text-sm text-text-secondary file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-primary file:text-primary-soft hover:file:bg-primary-hover"
              />
              <Button type="submit" disabled={uploading}>
                {uploading ? 'Uploading…' : 'Upload CSV'}
              </Button>
              {uploadError && (
                <p className="mt-2 text-xs text-danger">
                  {uploadError}
                </p>
              )}
              {uploadSuccess && (
                <p className="mt-2 text-xs text-success">
                  {uploadSuccess}
                </p>
              )}
            </form>
          </div>
        </div>
      </Card>

      {hasData && (
        <>
          {/* Summary metrics */}
          <div className="grid gap-4 md:grid-cols-3">
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-md bg-primary-soft text-primary">
                  <Database className="w-5 h-5" aria-hidden="true" />
                </div>
                <div aria-label="Dataset count card">
                  <p className="text-xs text-text-muted">Datasets</p>
                  <p className="text-xl font-semibold text-text">
                    {formatNumber(datasetCount)}
                  </p>
                </div>
              </div>
            </Card>
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-md bg-primary-soft text-primary">
                  <Clock className="w-5 h-5" aria-hidden="true" />
                </div>
                <div>
                  <p className="text-xs text-text-muted">Analyses run</p>
                  <p className="text-xl font-semibold text-text">
                    {formatNumber(analysisCount)}
                  </p>
                </div>
              </div>
            </Card>
          </div>

          {/* Recent datasets */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <div className="p-4 border-b border-border">
                <h2 className="text-sm font-semibold text-text">
                  Recent datasets
                </h2>
              </div>
              <div className="overflow-x-auto p-4">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr>
                      <th
                        scope="col"
                        className="pb-2 font-medium text-text-muted"
                      >
                        Name
                      </th>
                      <th
                        scope="col"
                        className="pb-2 font-medium text-text-muted text-right"
                      >
                        Rows
                      </th>
                      <th
                        scope="col"
                        className="pb-2 font-medium text-text-muted text-right"
                      >
                        Columns
                      </th>
                      <th
                        scope="col"
                        className="pb-2 font-medium text-text-muted"
                      >
                        Uploaded
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {datasets?.slice(0, 5).map((dataset) => (
                      <tr key={dataset.id} className="border-t border-border">
                        <td className="py-3 text-text">
                          <Link
                            to={`/datasets/${dataset.id}`}
                            className="text-primary hover:underline"
                          >
                            {dataset.name}
                          </Link>
                        </td>
                        <td className="py-3 text-text-muted text-right tabular-nums">
                          {formatNumber(dataset.row_count)}
                        </td>
                        <td className="py-3 text-text-muted text-right tabular-nums">
                          {formatNumber(dataset.column_count)}
                        </td>
                        <td className="py-3 text-text-muted">
                          {formatDate(dataset.created_at)}
                        </td>
                      </tr>
                    ))}
                    {(datasets?.length ?? 0) === 0 && (
                      <tr>
                        <td colSpan={4} className="py-4 text-center text-text-muted">
                          No datasets yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Card>

            {/* Recent analyses */}
            <Card>
              <div className="p-4 border-b border-border">
                <h2 className="text-sm font-semibold text-text">
                  Recent analyses
                </h2>
              </div>
              <div className="p-4 space-y-3">
                {conversations?.slice(0, 5).map((conv) => (
                  <div
                    key={conv.id}
                    className="p-3 rounded-md border border-border bg-surface hover:bg-surface-muted transition-colors"
                  >
                    <div className="flex justify-between items-start">
                      <div>
                        <p className="text-sm font-medium text-text">
                          {conv.title || 'Untitled analysis'}
                        </p>
                        <p className="text-xs text-text-muted truncate max-w-xs">
                          Dataset: {truncateId(conv.dataset_id)}
                        </p>
                      </div>
                      <p className="text-xs text-text-muted">
                        {formatDate(conv.created_at)}
                      </p>
                    </div>
                  </div>
                ))}
                {(conversations?.length ?? 0) === 0 && (
                  <p className="text-xs text-text-muted text-center py-4">
                    No analyses yet.
                  </p>
                )}
              </div>
            </Card>
          </div>
        </>
      )}

      {!hasData && (
        <EmptyDatasetState
          action={
            <Button type="button" onClick={() => {
              fileInputRef.current?.click()
            }}
            disabled={uploading}>
              {uploading ? 'Uploading…' : 'Upload a CSV'}
            </Button>
          }
        />
      )}
    </div>
  )
}
