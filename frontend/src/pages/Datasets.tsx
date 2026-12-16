import { useState, useCallback, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  datasetsApi,
  handleDatasetError,
  type DatasetListItem,
  type DatasetUploadResponse,
} from '../api/datasets'
import { configApi, type PublicConfig } from '../api/config'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { Dialog } from '../components/ui/dialog'
import { EmptyState } from '../components/ui/empty-state'
import { ErrorState } from '../components/ui/error-state'
import { SkeletonTable } from '../components/ui/skeleton'
import { StatusIndicator } from '../components/ui/status-indicator'
import { UploadCSV } from '../components/upload/UploadCSV'
import { Upload } from 'lucide-react'
import { formatNumber, formatDate } from '../lib/format'
import { getStatusDisplay } from '../lib/status'

export default function Datasets() {
  const navigate = useNavigate()
  const [datasets, setDatasets] = useState<DatasetListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [uploadOpen, setUploadOpen] = useState(false)
  const [config, setConfig] = useState<PublicConfig | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [response, configResponse] = await Promise.all([
        datasetsApi.list(),
        configApi.get().catch(() => null),
      ])
      setDatasets(response.items)
      setConfig(configResponse)
    } catch (err) {
      setError(handleDatasetError(err).message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleUploadSuccess = useCallback(
    (result: DatasetUploadResponse) => {
      setUploadOpen(false)
      navigate(`/datasets/${result.id}`)
    },
    [navigate]
  )

  const maxUploadMB = config?.max_upload_size_mb ?? 25

  if (loading) {
    return (
      <Card role="status" aria-label="Loading datasets">
        <div className="border-b border-border p-4">
          <div className="h-5 w-40 animate-pulse rounded bg-surface-muted" />
        </div>
        <div className="p-4">
          <SkeletonTable rows={4} columns={5} />
        </div>
      </Card>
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
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3">
          <h2 className="text-sm font-semibold text-text">
            Your datasets ({formatNumber(datasets.length)})
          </h2>
          <Button type="button" size="sm" onClick={() => setUploadOpen(true)}>
            <Upload className="mr-2 h-4 w-4" aria-hidden="true" />
            Upload CSV
          </Button>
        </div>
        {datasets.length > 0 ? (
          <div className="overflow-x-auto p-4">
            <table className="w-full text-left text-sm">
              <thead>
                <tr>
                  <th scope="col" className="pb-3 font-medium text-text-muted">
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
                  <th scope="col" className="pb-3 pl-3 font-medium text-text-muted">
                    Status
                  </th>
                  <th scope="col" className="pb-3 pl-3 font-medium text-text-muted">
                    Uploaded
                  </th>
                </tr>
              </thead>
              <tbody>
                {datasets.map((dataset) => {
                  const statusDisplay = getStatusDisplay(dataset.status)
                  return (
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
                      <td className="py-3 pl-3">
                        <StatusIndicator
                          status={statusDisplay.status}
                          label={statusDisplay.label}
                        />
                      </td>
                      <td className="whitespace-nowrap py-3 pl-3 text-text-muted">
                        {formatDate(dataset.created_at)}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            title="No datasets yet"
            description="Upload a CSV file to create your first dataset."
            action={
              <Button type="button" onClick={() => setUploadOpen(true)}>
                <Upload className="mr-2 h-4 w-4" aria-hidden="true" />
                Upload CSV
              </Button>
            }
          />
        )}
      </Card>

      <Dialog
        open={uploadOpen}
        onOpenChange={setUploadOpen}
        title="Upload CSV file"
        description={`CSV only, up to ${maxUploadMB} MB. Your file is validated before it is stored.`}
      >
        <UploadCSV
          variant="compact"
          maxSizeMB={maxUploadMB}
          onSuccess={handleUploadSuccess}
        />
      </Dialog>
    </div>
  )
}
