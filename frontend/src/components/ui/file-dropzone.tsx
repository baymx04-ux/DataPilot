import * as React from 'react'
import { Upload } from 'lucide-react'

export interface FileDropzoneProps {
  onFileSelected: (file: File) => void
  disabled?: boolean
  accept?: string
  maxSizeBytes?: number
}

const ACCEPTED_CSV = '.csv'

export function FileDropzone({
  onFileSelected,
  disabled = false,
  accept = ACCEPTED_CSV,
  maxSizeBytes,
}: FileDropzoneProps) {
  const [isDragActive, setIsDragActive] = React.useState(false)
  const [validationError, setValidationError] = React.useState<string | null>(
    null
  )
  const inputRef = React.useRef<HTMLInputElement>(null)
  const inputId = React.useId()
  const errorId = `${inputId}-error`
  const hintId = `${inputId}-hint`

  const maxMB = maxSizeBytes
    ? Math.round(maxSizeBytes / (1024 * 1024))
    : null

  const validateFile = React.useCallback(
    (file: File): string | null => {
      if (!file.name.toLowerCase().endsWith('.csv')) {
        return 'Only CSV files are accepted.'
      }
      if (maxSizeBytes && file.size > maxSizeBytes) {
        return `File exceeds the maximum size of ${maxMB ?? Math.round(maxSizeBytes / (1024 * 1024))} MB.`
      }
      return null
    },
    [maxSizeBytes, maxMB]
  )

  const openFilePicker = React.useCallback(() => {
    if (disabled) return
    inputRef.current?.click()
  }, [disabled])

  const handleSelect = React.useCallback(
    (files: FileList | null) => {
      if (disabled || !files || files.length === 0) return
      const file = files[0]
      const error = validateFile(file)
      if (error) {
        setValidationError(error)
        return
      }
      setValidationError(null)
      onFileSelected(file)
    },
    [disabled, validateFile, onFileSelected]
  )

  const handleDragOver = React.useCallback(
    (event: React.DragEvent<HTMLButtonElement>) => {
      event.preventDefault()
      event.stopPropagation()
      if (disabled) return
      setIsDragActive(true)
    },
    [disabled]
  )

  const handleDragLeave = React.useCallback(
    (event: React.DragEvent<HTMLButtonElement>) => {
      event.preventDefault()
      event.stopPropagation()
      setIsDragActive(false)
    },
    []
  )

  const handleDrop = React.useCallback(
    (event: React.DragEvent<HTMLButtonElement>) => {
      event.preventDefault()
      event.stopPropagation()
      setIsDragActive(false)
      if (disabled) return
      handleSelect(event.dataTransfer.files)
    },
    [disabled, handleSelect]
  )

  const dropZoneClass = `w-full rounded-lg border-2 border-dashed p-8 text-center transition-colors duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 ${
    disabled
      ? 'cursor-not-allowed border-border bg-surface-muted text-text-muted'
      : isDragActive
        ? 'border-primary bg-primary-soft text-primary'
        : 'border-border bg-surface hover:border-border-strong hover:bg-surface-muted'
  }`

  return (
    <div className="w-full">
      <button
        type="button"
        className={dropZoneClass}
        disabled={disabled}
        onClick={openFilePicker}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        aria-describedby={validationError ? errorId : hintId}
      >
        <span className="flex flex-col items-center justify-center gap-3">
          <span
            className={`flex h-10 w-10 items-center justify-center rounded-full ${
              isDragActive
                ? 'bg-primary text-white'
                : 'bg-surface-muted text-text-secondary'
            }`}
            aria-hidden="true"
          >
            <Upload className="h-5 w-5" />
          </span>
          <span className="text-sm font-semibold text-text">
            {isDragActive ? 'Drop CSV file here' : 'Drag and drop a CSV file'}
          </span>
          <span className="text-xs text-text-secondary">
            or{' '}
            <span className="font-medium text-primary underline underline-offset-4">
              browse files
            </span>
          </span>
          <span id={hintId} className="text-xs text-text-muted">
            CSV only{maxMB ? ` · Max ${maxMB} MB` : ''}
          </span>
        </span>
      </button>
      <input
        ref={inputRef}
        id={inputId}
        type="file"
        accept={accept}
        className="sr-only"
        tabIndex={-1}
        aria-hidden="true"
        onChange={(event) => {
          handleSelect(event.target.files)
          event.target.value = ''
        }}
        disabled={disabled}
      />
      {validationError && (
        <p id={errorId} className="mt-2 text-xs text-danger" role="alert">
          {validationError}
        </p>
      )}
    </div>
  )
}
