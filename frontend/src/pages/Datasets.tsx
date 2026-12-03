import { useState, useCallback, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
  datasetsApi,
  handleDatasetError,
  type DatasetListItem,
} from '../api/datasets'
import { UploadCSV } from '../components/upload/UploadCSV'
import { Card } from '../components/ui/card'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton } from '../components/ui/skeleton'
import { StatusIndicator } from '../components/ui/status-indicator'
import { formatNumber, formatDate } from '../lib/format'

const MAX_UPLOAD_SIZE_MB = 25

export default function Datasets() {
  const [datasets, setDatasets] = useState<DatasetListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await datasetsApi.list()
      setDatasets(response.items)
    } catch (err) {
      setError(handleDatasetError(err).message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleUploadSuccess = useCallback(() => {
    loadData()
  }, [loadData])

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="w-48 h-6 mb-4" />
        <Skeleton className="w-1/2 h-4" />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorState
        title="Unable to load datasets"
        description={error}
        onRetry={loadData}
      />
    )
  }

  return (
    <div className="space-y-6">
      {/* Upload CSV */}
      <Card>
        <div className="p-6">
          <UploadCSV maxSizeMB={MAX_UPLOAD_SIZE_MB} onSuccess={handleUploadSuccess} />
        </div>
      </Card>

      {/* Dataset list */}
      <Card>
        <div className="p-4 border-b border-border">
          <h2 className="text-sm font-semibold text-text">
            Your datasets ({datasets.length})
          </h2>
        </div>
        <div className="overflow-x-auto p-4">
          <table className="w-full text-left text-sm">
            <thead>
              <tr>
                <th scope="col" className="pb-3 font-medium text-text-muted">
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
                  Status
                </th>
                <th scope="col" className="pb-2 font-medium text-text-muted">
                  Uploaded
                </th>
              </tr>
            </thead>
            <tbody>
              {(datasets?.length ?? 0) > 0 ? (
                datasets.map((dataset) => (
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
                    </td>
                    <td className="py-3 text-text-muted">
                      {formatDate(dataset.created_at)}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-text-muted">
                    No datasets yet. Upload your first CSV file above.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
