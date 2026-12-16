import { CloudUpload, CheckCircle2, AlertCircle, FileText } from 'lucide-react'
import { Button } from '../ui/button'
import { Card } from '../ui/card'
import { IconButton } from '../ui/button'
import type { DatasetUploadResponse } from '../../api/datasets'
import { FileDropzone } from '../ui/file-dropzone'
import { useDatasetUpload } from '../../hooks/useDatasetUpload'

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
  } = useDatasetUpload({ maxSizeMB, onSuccess })

  if (variant === 'compact') {
    return (
      <div className="w-full">
        <FileDropzone
          onFileSelected={handleFileSelected}
          disabled={disabled || uploading}
          maxSizeBytes={maxSizeMB * 1024 * 1024}
        />
        {selectedFile && (
          <div className="mt-4 p-3 rounded-md border border-border bg-surface flex items-center gap-3">
            <div className="p-2 rounded-md bg-surface-muted text-text-secondary">
              <FileText className="w-4 h-4" />
            </div>
            <div className="flex-1">
              <p className="text-sm font-medium text-text truncate">
                {selectedFile.name}
              </p>
              <p className="text-xs text-text-muted">
                {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB • CSV
              </p>
            </div>
            <IconButton
              onClick={handleRemoveFile}
              disabled={uploading}
              aria-label="Remove file"
            >
              <span className="w-4 h-4">×</span>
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
      </div>
    )
  }

  // Full variant - standalone upload card
  return (
    <Card>
      <div className="p-6">
        <FileDropzone
          onFileSelected={handleFileSelected}
          disabled={disabled || uploading}
          maxSizeBytes={maxSizeMB * 1024 * 1024}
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
                  {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB • CSV
                </p>
              </div>
              <IconButton
                onClick={handleRemoveFile}
                disabled={uploading}
                aria-label="Remove file"
              >
                <span className="w-4 h-4">×</span>
              </IconButton>
            </div>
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
      </div>
    </Card>
  )
}
