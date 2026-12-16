import { useState, useCallback, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  datasetsApi,
  type DatasetListItem,
  type DatasetUploadResponse,
} from '../api/datasets'
import {
  conversationHistoryApi,
  type ConversationHistoryItem,
} from '../api/conversations'
import { configApi, type PublicConfig } from '../api/config'
import { Card } from '../components/ui/card'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton, SkeletonTable } from '../components/ui/skeleton'
import { Database, Clock, CloudUpload } from 'lucide-react'
import { UploadCSV } from '../components/upload/UploadCSV'
import { formatDate, formatNumber } from '../lib/format'

export default function Dashboard() {
  const navigate = useNavigate()
  const [datasets, setDatasets] = useState<DatasetListItem[] | null>(null)
  const [analyses, setAnalyses] = useState<ConversationHistoryItem[] | null>(
    null
  )
  const [config, setConfig] = useState<PublicConfig | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [datasetsResponse, historyItems, configResponse] =
        await Promise.all([
          datasetsApi.list(),
          conversationHistoryApi.list(),
          configApi.get().catch(() => null),
        ])
      setDatasets(datasetsResponse.items)
      setAnalyses(historyItems)
      setConfig(configResponse)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleUploadSuccess = useCallback(
    (result: DatasetUploadResponse) => {
      navigate(`/datasets/${result.id}`)
    },
    [navigate]
  )

  const datasetCount = datasets?.length ?? 0
  const analysisCount = analyses?.length ?? 0
  const hasData = datasetCount > 0 || analysisCount > 0
  const maxUploadMB = config?.max_upload_size_mb ?? 25

  if (loading) {
    return (
      <div className="space-y-6" role="status" aria-label="Loading overview">
        <Skeleton className="h-56 w-full" />
        <div className="grid gap-4 sm:grid-cols-2">
          <Skeleton className="h-20 w-full" />
          <Skeleton className="h-20 w-full" />
        </div>
        <SkeletonTable rows={4} columns={4} />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorState
        title="Unable to load overview"
        description={error}
        onRetry={loadData}
      />
    )
  }

  return (
    <div className="space-y-6">
      {/* Primary action: upload a CSV file */}
      <section aria-label="Upload a CSV file">
        <UploadCSV maxSizeMB={maxUploadMB} onSuccess={handleUploadSuccess} />
      </section>

      {!hasData && (
        <Card className="p-8 text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-surface-muted">
            <CloudUpload
              className="h-6 w-6 text-text-secondary"
              aria-hidden="true"
            />
          </div>
          <h2 className="text-base font-semibold text-text">
            Start with a CSV file
          </h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-text-muted">
            Upload a file above to create your first dataset, then ask a
            question about it in plain English.
          </p>
          <p className="mt-3 text-xs text-text-muted">
            CSV only · Up to {maxUploadMB} MB per file
          </p>
        </Card>
      )}

      {hasData && (
        <>
          {/* Summary metrics */}
          <div className="grid gap-4 sm:grid-cols-2">
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-md bg-primary-soft p-2 text-primary">
                  <Database className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <p className="text-xs text-text-muted">Datasets</p>
                  <p className="text-xl font-semibold tabular-nums text-text">
                    {formatNumber(datasetCount)}
                  </p>
                </div>
              </div>
            </Card>
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="rounded-md bg-primary-soft p-2 text-primary">
                  <Clock className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <p className="text-xs text-text-muted">Analyses run</p>
                  <p className="text-xl font-semibold tabular-nums text-text">
                    {formatNumber(analysisCount)}
                  </p>
                </div>
              </div>
            </Card>
          </div>

          {/* Recent datasets and analyses */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Card>
              <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
                <h2 className="text-sm font-semibold text-text">
                  Recent datasets
                </h2>
                <Link
                  to="/datasets"
                  className="rounded text-xs font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  View all
                </Link>
              </div>
              <div className="overflow-x-auto p-4">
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
                        className="pb-3 text-right font-medium text-text-muted"
                      >
                        Rows
                      </th>
                      <th
                        scope="col"
                        className="pb-3 text-right font-medium text-text-muted"
                      >
                        Columns
                      </th>
                      <th
                        scope="col"
                        className="pb-3 font-medium text-text-muted"
                      >
                        Uploaded
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {datasets?.slice(0, 5).map((dataset) => (
                      <tr key={dataset.id} className="border-t border-border">
                        <td className="py-3 pr-3 text-text">
                          <Link
                            to={`/datasets/${dataset.id}`}
                            className="rounded text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                          >
                            {dataset.name}
                          </Link>
                        </td>
                        <td className="py-3 text-right tabular-nums text-text-muted">
                          {formatNumber(dataset.row_count)}
                        </td>
                        <td className="py-3 text-right tabular-nums text-text-muted">
                          {formatNumber(dataset.column_count)}
                        </td>
                        <td className="whitespace-nowrap py-3 pl-3 text-text-muted">
                          {formatDate(dataset.created_at)}
                        </td>
                      </tr>
                    ))}
                    {(datasets?.length ?? 0) === 0 && (
                      <tr>
                        <td
                          colSpan={4}
                          className="py-4 text-center text-sm text-text-muted"
                        >
                          No datasets yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card>
              <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
                <h2 className="text-sm font-semibold text-text">
                  Recent analyses
                </h2>
                <Link
                  to="/history"
                  className="rounded text-xs font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  View all
                </Link>
              </div>
              <div className="space-y-3 p-4">
                {analyses?.slice(0, 5).map((analysis) => (
                  <Link
                    key={analysis.id}
                    to={`/datasets/${analysis.dataset_id}/analysis?conversation=${analysis.id}`}
                    className="block rounded-md border border-border bg-surface p-3 transition-colors hover:bg-surface-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-text">
                          {analysis.title || 'Untitled analysis'}
                        </p>
                        <p className="truncate text-xs text-text-muted">
                          Dataset: {analysis.dataset_name}
                        </p>
                        {(analysis.analysis_question ??
                          analysis.latest_message_preview) && (
                          <p className="mt-1 truncate text-xs text-text-secondary">
                            {analysis.analysis_question ??
                              analysis.latest_message_preview}
                          </p>
                        )}
                      </div>
                      <p className="shrink-0 whitespace-nowrap text-xs text-text-muted">
                        {formatDate(analysis.updated_at ?? analysis.created_at)}
                      </p>
                    </div>
                  </Link>
                ))}
                {(analyses?.length ?? 0) === 0 && (
                  <p className="py-4 text-center text-sm text-text-muted">
                    No analyses yet.
                  </p>
                )}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  )
}
