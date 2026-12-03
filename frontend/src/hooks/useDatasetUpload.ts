import { useState, useCallback } from 'react'
import {
  datasetsApi,
  handleDatasetError,
  type DatasetUploadResponse,
  type UploadProgress,
} from '../api/datasets'

export interface UseDatasetUploadReturn {
  selectedFile: File | null
  setSelectedFile: (file: File | null) => void
  uploading: boolean
  progress: UploadProgress | null
  error: string | null
  uploadResult: DatasetUploadResponse | null
  handleFileSelected: (file: File) => void
  handleUpload: () => Promise<void>
  handleRetry: () => void
  handleCancel: () => void
  handleRemoveFile: () => void
  reset: () => void
}

/**
 * Shared hook for CSV upload. Provides validation, progress tracking,
 * retry, cancel, and upload state management.
 */
export function useDatasetUpload({
  maxSizeMB = 25,
  onSuccess,
}: {
  maxSizeMB?: number
  onSuccess?: (result: DatasetUploadResponse) => void
} = {}): UseDatasetUploadReturn {
  const abortControllerRef = useState<AbortController | null>(null)

  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState<UploadProgress | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [uploadResult, setUploadResult] = useState<DatasetUploadResponse | null>(null)

  const maxBytes = maxSizeMB * 1024 * 1024

  const handleFileSelected = useCallback((file: File) => {
    setSelectedFile(file)
    setError(null)
    setUploadResult(null)
  }, [])

  const handleRemoveFile = useCallback(() => {
    setSelectedFile(null)
    setError(null)
    setUploadResult(null)
    setProgress(null)
  }, [])

  const handleUpload = useCallback(async () => {
    if (!selectedFile) return
    if (uploading) return

    // Client-side validation
    if (!selectedFile.name.toLowerCase().endsWith('.csv')) {
      setError('Only CSV files are accepted.')
      return
    }
    if (selectedFile.size > maxBytes) {
      setError(`File exceeds the maximum size of ${maxSizeMB} MB.`)
      return
    }
    if (selectedFile.size === 0) {
      setError('The file is empty. Please upload a non-empty CSV file.')
      return
    }

    const controller = new AbortController()
    abortControllerRef[0] = controller

    setUploading(true)
    setProgress(null)
    setError(null)

    try {
      const result = await datasetsApi.upload(selectedFile, (progressUpdate) => {
        setProgress(progressUpdate)
      })

      if (controller.signal.aborted) return

      setUploadResult(result)
      setUploading(false)
      setProgress(null)
      onSuccess?.(result)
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
  }, [selectedFile, uploading, maxSizeMB, maxBytes, onSuccess])

  const handleRetry = useCallback(() => {
    setError(null)
    if (selectedFile) {
      void handleUpload()
    }
  }, [selectedFile, handleUpload])

  const handleCancel = useCallback(() => {
    abortControllerRef[0]?.abort()
    setUploading(false)
    setProgress(null)
    setError(null)
  }, [])

  const reset = useCallback(() => {
    setSelectedFile(null)
    setUploading(false)
    setProgress(null)
    setError(null)
    setUploadResult(null)
  }, [])

  return {
    selectedFile,
    setSelectedFile,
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
  }
}
