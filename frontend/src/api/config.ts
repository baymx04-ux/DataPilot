import { api, extractError } from './client'

export interface PublicConfig {
  app_name: string
  ai_model: string
  max_upload_size_mb: number
  max_csv_rows: number
  max_csv_columns: number
  gemini_timeout_seconds: number
  sandbox_timeout_seconds: number
  max_agent_attempts: number
  max_concurrent_sandbox_jobs: number
}

export class ConfigError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ConfigError'
  }
}

export const configApi = {
  get: async (): Promise<PublicConfig> => {
    const response = await api.get<PublicConfig>('/api/v1/config')
    return response.data
  },
}

export const handleConfigError = (error: unknown): ConfigError => {
  return new ConfigError(extractError(error))
}
