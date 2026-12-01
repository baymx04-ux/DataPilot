import { api, extractError } from './client'

export interface DatasetUploadResponse {
  id: string
  name: string
  storage_key: string
  original_filename: string
  content_type: string | null
  file_size_bytes: number | null
  sha256: string | null
  row_count: number | null
  column_count: number | null
  status: string
  created_at: string
}

export interface DatasetListItem {
  id: string
  name: string
  row_count: number | null
  column_count: number | null
  status: string
  created_at: string
}

export interface DatasetListResponse {
  items: DatasetListItem[]
  total: number
  page: number
  page_size: number
}

export interface UploadProgress {
  loaded: number
  total: number
  percent: number
}

export class DatasetError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'DatasetError'
  }
}

export const datasetsApi = {
  upload: async (
    file: File,
    onProgress?: (progress: UploadProgress) => void
  ): Promise<DatasetUploadResponse> => {
    const formData = new FormData()
    formData.append('file', file)

    const response = await api.post<DatasetUploadResponse>(
      '/api/v1/datasets',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          if (!onProgress || !progressEvent.total) return
          onProgress({
            loaded: progressEvent.loaded,
            total: progressEvent.total,
            percent: Math.round((progressEvent.loaded / progressEvent.total) * 100),
          })
        },
      }
    )
    return response.data
  },

  list: async (): Promise<DatasetListResponse> => {
    const response = await api.get<DatasetListResponse>('/api/v1/datasets')
    return response.data
  },
}

export const handleDatasetError = (error: unknown): DatasetError => {
  return new DatasetError(extractError(error))
}
