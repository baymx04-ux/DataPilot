import {
  CloudUpload,
  CheckCircle2,
  AlertCircle,
  FileText,
  Loader2,
  X,
} from 'lucide-react'
import { Button, IconButton } from '../ui/button'
import { Card } from '../ui/card'
import type { DatasetUploadResponse } from '../../api/datasets'
import { FileDropzone } from '../ui/file-dropzone'
import { useDatasetUpload } from '../../hooks/useDatasetUpload'
import { formatFileSize, formatNumber } from '../../lib/format'

export interface UploadCSVProps {
  disabled?: boolean
  maxSizeMB?: number
  onSuccess?: (result: DatasetUploadResponse) => void
  variant?: 'full' | 'compact'
}

export function UploadCSV({
  disabled = false,
  maxSizeMB = 25,
  onSuccess,
  variant = 'full',
}: UploadCSVProps) {
  const {
    selectedFile,
    uploading,
    progress,
    error,
    uploadResult,
    handleFileSelected,
    handleUpload,
    handleRetry,
    handleCancel,
    handleRemoveFile,
    reset,
  } = useDatasetUpload({ maxSizeMB, onSuccess })

  const maxSizeBytes = maxSizeMB * 1024 * 1024
  const percent = progress?.percent ?? 0
  const isCompact = variant === 'compact'

  const content = (
    <div className={isCompact ? 'w-full' : 'p-6'}>
      <FileDropzone
        onFileSelected={handleFileSelected}
        disabled={disabled || uploading}
        maxSizeBytes={maxSizeBytes}
      />

      {selectedFile && !uploadResult && (
        <div className="mt-4 flex items-center gap-3 rounded-md border border-border bg-surface p-3">
          <div className="rounded-md bg-surface-muted p-2 text-text-secondary">
            <FileText className="h-4 w-4" aria-hidden="true" />
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-text">
              {selectedFile.name}
            </p>
            <p className="text-xs text-text-muted">
              {formatFileSize(selectedFile.size)} · CSV
            </p>
          </div>
          <IconButton
            type="button"
            size="sm"
            variant="ghost"
            onClick={handleRemoveFile}
            disabled={uploading}
            aria-label="Remove selected file"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </IconButton>
        </div>
      )}

      {selectedFile && !uploadResult && !uploading && (
        <div className="mt-4">
          <Button
            type="button"
            onClick={handleUpload}
            disabled={disabled}
            className="w-full"
          >
            <CloudUpload className="mr-2 h-4 w-4" aria-hidden="true" />
            Start upload
          </Button>
        </div>
      )}

      {uploading && (
        <div className="mt-4 space-y-3">
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-2 text-sm text-text-secondary">
              <Loader2
                className="h-4 w-4 animate-spin text-primary"
                aria-hidden="true"
              />
              Uploading
            </span>
            <span className="text-sm font-medium tabular-nums text-text">
              {progress ? `${percent}%` : '…'}
            </span>
          </div>
          <div
            className="h-2 w-full overflow-hidden rounded-full bg-surface-muted"
            role="progressbar"
            aria-label="Upload progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress ? percent : undefined}
          >
            <div
              className="h-2 rounded-full bg-primary transition-all duration-300"
              style={{ width: `${percent}%` }}
            />
          </div>
          <div>
            <button
              type="button"
              onClick={handleCancel}
              className="rounded text-xs font-medium text-danger underline underline-offset-4 hover:text-danger-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            >
              Cancel upload
            </button>
          </div>
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mt-4 rounded-md border border-danger bg-danger-soft p-3"
        >
          <div className="flex items-start gap-2">
            <AlertCircle
              className="mt-0.5 h-4 w-4 shrink-0 text-danger"
              aria-hidden="true"
            />
            <p className="text-sm text-danger">{error}</p>
          </div>
          {!uploading && selectedFile && (
            <button
              type="button"
              onClick={handleRetry}
              className="mt-2 rounded text-xs font-medium text-primary underline underline-offset-4 hover:text-primary-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            >
              Retry upload
            </button>
          )}
        </div>
      )}

      {uploadResult && (
        <div
          role="status"
          className="mt-4 rounded-md border border-success/30 bg-success-soft p-4"
        >
          <div className="flex items-start gap-3">
            <div className="rounded-md bg-success p-2 text-white">
              <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="min-w-0 flex-1">
              <h2 className="text-sm font-semibold text-text">
                Upload complete
              </h2>
              <p className="mt-0.5 break-words text-xs text-text-secondary">
                {uploadResult.original_filename} —{' '}
                {formatNumber(uploadResult.row_count)} rows,{' '}
                {formatNumber(uploadResult.column_count)} columns
              </p>
              <button
                type="button"
                onClick={reset}
                className="mt-2 rounded text-xs font-medium text-primary underline underline-offset-4 hover:text-primary-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                Upload another file
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )

  return isCompact ? content : <Card>{content}</Card>
}
