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

export interface DatasetDetail {
  id: string
  name: string
  storage_key: string
  original_filename: string
  content_type: string | null
  file_size_bytes: number | null
  sha256: string | null
  row_count: number | null
  column_count: number | null
  schema_json: Record<string, unknown> | null
  profile_json: Record<string, unknown> | null
  status: string
  created_at: string
}

export interface DatasetPreviewResponse {
  columns: string[]
  rows: string[][]
  total_rows: number
  page: number
  page_size: number
}

export interface DatasetProfileResponse {
  schema: Record<string, unknown> | null
  profile: Record<string, unknown> | null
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
    onProgress?: (progress: UploadProgress) => void,
    signal?: AbortSignal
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
        signal,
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

  get: async (id: string): Promise<DatasetDetail> => {
    const response = await api.get<DatasetDetail>(`/api/v1/datasets/${id}`)
    return response.data
  },

  preview: async (
    id: string,
    page: number,
    page_size: number
  ): Promise<DatasetPreviewResponse> => {
    const response = await api.get<DatasetPreviewResponse>(
      `/api/v1/datasets/${id}/preview`,
      { params: { page, page_size } }
    )
    return response.data
  },

  profile: async (id: string): Promise<DatasetProfileResponse> => {
    const response = await api.get<DatasetProfileResponse>(
      `/api/v1/datasets/${id}/profile`
    )
    return response.data
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/api/v1/datasets/${id}`)
  },
}

export const handleDatasetError = (error: unknown): DatasetError => {
  return new DatasetError(extractError(error))
}
