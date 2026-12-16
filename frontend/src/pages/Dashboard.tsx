import { useState, useCallback, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
  datasetsApi,
  type DatasetListItem,
} from '../api/datasets'
import {
  conversationHistoryApi,
  type ConversationHistoryItem,
} from '../api/conversations'
import { Card } from '../components/ui/card'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton, SkeletonTable } from '../components/ui/skeleton'
import { Database, Clock, CloudUpload } from 'lucide-react'
import { UploadCSV } from '../components/upload/UploadCSV'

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

export default function Dashboard() {
  const [datasets, setDatasets] = useState<DatasetListItem[] | null>(null)
  const [analyses, setAnalyses] = useState<ConversationHistoryItem[] | null>(
    null
  )
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [datasetsResponse, historyItems] = await Promise.all([
        datasetsApi.list(),
        conversationHistoryApi.list(),
      ])
      setDatasets(datasetsResponse.items)
      setAnalyses(historyItems)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const datasetCount = datasets?.length ?? 0
  const analysisCount = analyses?.length ?? 0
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
        description={error}
        onRetry={loadData}
      />
    )
  }

  return (
    <div className="space-y-6">
      {/* Upload CSV - primary action on Dashboard */}
      <Card>
        <div className="p-6">
          <UploadCSV maxSizeMB={25} onSuccess={loadData} />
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
                  <p className="text-xs text-text-muted">Analysis sessions</p>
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
                      <th scope="col" className="pb-2 font-medium text-text-muted">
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
                      <tr
                        key={dataset.id}
                        className="border-t border-border"
                      >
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
                {analyses?.slice(0, 5).map((analysis) => (
                  <Link
                    key={analysis.id}
                    to={`/datasets/${analysis.dataset_id}/analysis?conversation=${analysis.id}`}
                    className="block p-3 rounded-md border border-border bg-surface hover:bg-surface-muted transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                  >
                    <div className="flex justify-between items-start gap-3">
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-text truncate">
                          {analysis.title || 'Untitled analysis'}
                        </p>
                        <p className="text-xs text-text-muted truncate">
                          Dataset: {analysis.dataset_name}
                        </p>
                        {(analysis.analysis_question ??
                          analysis.latest_message_preview) && (
                          <p className="mt-1 text-xs text-text-muted truncate">
                            {analysis.analysis_question ??
                              analysis.latest_message_preview}
                          </p>
                        )}
                      </div>
                      <p className="shrink-0 text-xs text-text-muted">
                        {formatDate(analysis.updated_at ?? analysis.created_at)}
                      </p>
                    </div>
                  </Link>
                ))}
                {(analyses?.length ?? 0) === 0 && (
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
        <div className="text-center py-12">
          <div className="w-16 h-16 rounded-full bg-surface-muted flex items-center justify-center mx-auto mb-4">
            <CloudUpload className="w-8 h-8 text-text-muted" />
          </div>
          <h2 className="text-sm font-semibold text-text mb-2">No datasets yet</h2>
          <p className="text-xs text-text-muted">
            Upload your first CSV file above to get started.
          </p>
        </div>
      )}
    </div>
  )
}
