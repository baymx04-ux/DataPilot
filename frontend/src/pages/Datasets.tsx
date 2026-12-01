import { useState, useCallback, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  datasetsApi,
  handleDatasetError,
  type DatasetUploadResponse,
  type UploadProgress,
} from '../api/datasets'
import { FileDropzone } from '../components/ui/file-dropzone'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { EmptyDatasetState } from '../components/ui/empty-state'
import { CloudUpload, FileText, CheckCircle2, AlertCircle } from 'lucide-react'

const MAX_UPLOAD_SIZE_MB = 25

export default function Datasets() {
  const navigate = useNavigate()
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState<UploadProgress | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [uploadResult, setUploadResult] = useState<DatasetUploadResponse | null>(null)
  const abortControllerRef = useRef<AbortController | null>(null)

  const handleFileSelected = useCallback((file: File) => {
    setSelectedFile(file)
    setError(null)
    setUploadResult(null)
  }, [])

  const handleUpload = useCallback(async () => {
    if (!selectedFile) return
    if (uploading) return

    const maxBytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if (selectedFile.size > maxBytes) {
      setError(`File exceeds the maximum size of ${MAX_UPLOAD_SIZE_MB} MB.`)
      return
    }
    if (!selectedFile.name.toLowerCase().endsWith('.csv')) {
      setError('Only CSV files are accepted.')
      return
    }

    setUploading(true)
    setProgress(null)
    setError(null)
    abortControllerRef.current = new AbortController()

    try {
      const result = await datasetsApi.upload(selectedFile, (progressUpdate) => {
        setProgress(progressUpdate)
      })
      // Only claim success after the backend confirms it.
      setUploadResult(result)
      setUploading(false)
      setProgress(null)
      // Navigate to the uploaded dataset detail page.
      navigate(`/datasets/${result.id}`)
    } catch (err) {
      if (err instanceof Error && err.name === 'AbortError') {
        setUploading(false)
        setProgress(null)
        return
      }
      setUploading(false)
      setProgress(null)
      setError(handleDatasetError(err).message)
    }
  }, [selectedFile, uploading, navigate])

  const handleRetry = useCallback(() => {
    setError(null)
    if (selectedFile) {
      void handleUpload()
    }
  }, [selectedFile, handleUpload])

  const handleCancel = useCallback(() => {
    abortControllerRef.current?.abort()
    setUploading(false)
    setProgress(null)
    setError(null)
  }, [])

  const fileSizeMB = (selectedFile?.size ?? 0) / (1024 * 1024)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-text">Datasets</h1>
        <p className="text-text-muted">
          Upload and manage your CSV datasets.
        </p>
      </div>

      {uploadResult && (
        <Card className="p-4 rounded-md border border-border bg-success-soft">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-md bg-success text-success-soft">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-text">
                Upload complete
              </h2>
              <p className="text-xs text-text-muted">
                {uploadResult.original_filename} — {uploadResult.row_count} rows, {uploadResult.column_count} columns
              </p>
            </div>
          </div>
        </Card>
      )}

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Upload CSV</h2>

          <FileDropzone
            onFileSelected={handleFileSelected}
            disabled={uploading}
            maxSizeBytes={MAX_UPLOAD_SIZE_MB * 1024 * 1024}
          />

          {selectedFile && (
            <div className="mt-6 p-4 rounded-md border border-border bg-surface">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-md bg-surface-muted text-text-secondary">
                  <FileText className="w-4 h-4" />
                </div>
                <div className="flex-1">
                  <p className="text-sm font-medium text-text truncate">
                    {selectedFile.name}
                  </p>
                  <p className="text-xs text-text-muted">
                    {fileSizeMB.toFixed(2)} MB • CSV
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedFile(null)
                    setError(null)
                    setUploadResult(null)
                  }}
                  className="inline-flex items-center justify-center w-8 h-8 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors"
                  aria-label="Remove file"
                >
                  <span className="w-4 h-4">×</span>
                </button>
              </div>
            </div>
          )}

          {selectedFile && !uploadResult && !uploading && (
            <div className="mt-4 flex items-center gap-2">
              <Button
                type="button"
                onClick={handleUpload}
                className="flex-1 md:flex-none"
              >
                <CloudUpload className="w-4 h-4 mr-2" />
                Start upload
              </Button>
            </div>
          )}

          {uploading && (
            <div className="mt-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-text-secondary">Uploading</span>
                <span className="text-sm font-medium text-text">
                  {progress ? `${progress.percent}%` : '…'}
                </span>
              </div>
              <div className="w-full bg-surface-muted rounded-full h-2">
                <div
                  className="h-2 rounded-full bg-primary transition-all duration-300"
                  style={{ width: `${progress?.percent ?? 0}%` }}
                ></div>
              </div>
              <div className="flex items-center justify-between">
                <button
                  type="button"
                  onClick={handleCancel}
                  className="text-xs text-danger hover:text-danger-hover underline underline-offset-4"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}

          {error && (
            <div className="mt-4 p-3 rounded-md border border-danger bg-danger-soft">
              <div className="flex items-start gap-2">
                <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5 text-danger" />
                <p className="text-sm text-danger">{error}</p>
              </div>
              {uploading === false && selectedFile && (
                <button
                  type="button"
                  onClick={handleRetry}
                  className="mt-2 text-xs text-primary underline underline-offset-4 hover:text-primary-hover"
                >
                  Retry
                </button>
              )}
            </div>
          )}
        </div>
      </Card>

      {!selectedFile && !uploading && !uploadResult && (
        <EmptyDatasetState
          action={
            <Button
              type="button"
              onClick={() => {
                const input = document.querySelector('input[type="file"]') as HTMLInputElement | null
                input?.click()
              }}
            >
              <CloudUpload className="w-4 h-4 mr-2" />
              Upload a CSV
            </Button>
          }
        />
      )}
    </div>
  )
}
