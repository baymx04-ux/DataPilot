import { useCallback, useEffect, useState } from 'react'
import { configApi, handleConfigError, type PublicConfig } from '../api/config'
import { Card } from '../components/ui/card'
import { ErrorState } from '../components/ui/error-state'
import { Skeleton } from '../components/ui/skeleton'

function SettingRow({
  label,
  description,
  value,
}: {
  label: string
  description?: string
  value: string
}) {
  return (
    <div className="flex items-center justify-between gap-4">
      <div>
        <p className="text-sm text-text">{label}</p>
        {description && <p className="text-xs text-text-muted">{description}</p>}
      </div>
      <span className="shrink-0 text-xs font-medium text-primary text-right">
        {value}
      </span>
    </div>
  )
}

export default function SettingsPage() {
  const [config, setConfig] = useState<PublicConfig | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadConfig = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setConfig(await configApi.get())
    } catch (err) {
      setError(handleConfigError(err).message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadConfig()
  }, [loadConfig])

  if (loading) {
    return (
      <div className="space-y-6">
        <Card>
          <div className="p-6 space-y-4">
            <Skeleton className="w-40 h-4" />
            <Skeleton className="w-full h-4" />
            <Skeleton className="w-full h-4" />
          </div>
        </Card>
        <Card>
          <div className="p-6 space-y-4">
            <Skeleton className="w-40 h-4" />
            <Skeleton className="w-full h-4" />
            <Skeleton className="w-full h-4" />
          </div>
        </Card>
      </div>
    )
  }

  if (error || !config) {
    return (
      <ErrorState
        title="Unable to load settings"
        description="Please check your connection and try again."
        error={error ?? undefined}
        onRetry={loadConfig}
      />
    )
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Application</h2>
          <div className="space-y-4">
            <SettingRow label="Application name" value={config.app_name} />
          </div>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Data</h2>
          <div className="space-y-4">
            <SettingRow
              label="Maximum upload size"
              description="Per CSV file"
              value={`${config.max_upload_size_mb} MB`}
            />
            <SettingRow
              label="Maximum CSV rows"
              value={config.max_csv_rows.toLocaleString()}
            />
            <SettingRow
              label="Maximum CSV columns"
              value={config.max_csv_columns.toLocaleString()}
            />
            <SettingRow
              label="Supported formats"
              description="CSV only"
              value=".csv"
            />
          </div>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Analysis</h2>
          <div className="space-y-4">
            <SettingRow
              label="Default AI model"
              description="Used for planning and generating analysis code"
              value={config.ai_model}
            />
            <SettingRow
              label="AI request timeout"
              value={`${config.gemini_timeout_seconds} seconds`}
            />
            <SettingRow
              label="Sandbox timeout"
              description="Maximum execution time for analysis code"
              value={`${config.sandbox_timeout_seconds} seconds`}
            />
            <SettingRow
              label="Maximum agent attempts"
              value={String(config.max_agent_attempts)}
            />
            <SettingRow
              label="Concurrent sandbox jobs"
              value={String(config.max_concurrent_sandbox_jobs)}
            />
          </div>
        </div>
      </Card>
    </div>
  )
}
