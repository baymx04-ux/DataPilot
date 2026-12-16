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
  const [validationError, setValidationError] = React.useState<string | null>(null)
  const inputRef = React.useRef<HTMLInputElement>(null)
  const inputId = React.useId()

  const validateFile = React.useCallback(
    (file: File): string | null => {
      if (!file.name.toLowerCase().endsWith('.csv')) {
        return 'Only CSV files are accepted.'
      }
      if (maxSizeBytes && file.size > maxSizeBytes) {
        const maxMB = Math.round(maxSizeBytes / (1024 * 1024))
        return `File exceeds the maximum size of ${maxMB} MB.`
      }
      return null
    },
    [maxSizeBytes]
  )

  const handleFileInputClick = React.useCallback(() => {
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
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault()
      event.stopPropagation()
      if (disabled) return
      setIsDragActive(true)
    },
    [disabled]
  )

  const handleDragLeave = React.useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault()
      event.stopPropagation()
      setIsDragActive(false)
    },
    []
  )

  const handleDrop = React.useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault()
      event.stopPropagation()
      setIsDragActive(false)
      if (disabled) return
      const file = event.dataTransfer.files[0]
      if (!file) return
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

  const dropZoneClass = React.useMemo(
    () =>
      `rounded-lg border-2 border-dashed p-8 text-center transition-colors duration-200 ${
        disabled
          ? 'bg-surface-muted border-border text-text-muted pointer-events-none'
          : isDragActive
            ? 'bg-primary-soft border-primary text-primary'
            : 'bg-surface border-border hover:bg-surface-muted hover:border-border-strong'
      }`,
    [disabled, isDragActive]
  )

  return (
    <div className="w-full">
      <div
        className={dropZoneClass}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={handleFileInputClick}
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-disabled={disabled || undefined}
        aria-label="Drag and drop a CSV file here, or click to browse"
        onKeyDown={(event) => {
          if (disabled) return
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault()
            handleFileInputClick()
          }
        }}
      >
        <input
          ref={inputRef}
          id={inputId}
          type="file"
          accept={accept}
          className="sr-only"
          onChange={(event) => {
            handleSelect(event.target.files)
            event.target.value = ''
          }}
          disabled={disabled}
        />
        <div className="flex flex-col items-center justify-center gap-3">
          <div className={`w-10 h-10 rounded-full flex items-center justify-center ${isDragActive ? 'bg-primary text-primary-soft' : 'bg-surface-muted text-text-secondary'}`}>
            <Upload className="w-5 h-5" />
          </div>
          <h3 className="text-sm font-semibold text-text">
            {isDragActive ? 'Drop CSV file here' : 'Drag and drop a CSV file'}
          </h3>
          <p className="text-xs text-text-secondary">
            or <span className="font-medium underline underline-offset-4">browse files</span>
          </p>
          <p className="text-xs text-text-muted">
            CSV only • {maxSizeBytes ? `Max ${Math.round(maxSizeBytes / (1024 * 1024))} MB` : ''}
          </p>
        </div>
      </div>
      {validationError && (
        <p className="mt-2 text-xs text-danger">{validationError}</p>
      )}
    </div>
  )
}
