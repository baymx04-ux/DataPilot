/**
 * Verification summary component.
 *
 * Displays the independent verification status for an analysis result.
 * Statuses are taken directly from the backend and never inferred from
 * successful execution. A green "verified" badge is only shown when the
 * backend explicitly returns "verified".
 */

import { StatusIndicator } from '../../components/ui/status-indicator'
import { Card } from '../../components/ui/card'

interface VerificationSummaryProps {
  status: string | null
  metricName: string | null
  explanation: string | null
  primaryValue: unknown
  independentValue: unknown
}

export function VerificationSummary({
  status,
  metricName,
  explanation,
  primaryValue,
  independentValue,
}: VerificationSummaryProps) {
  if (!status) {
    return null
  }

  const isVerified = status === 'verified'
  const isErrorOrMismatch =
    status === 'mismatch' || status === 'verification_error'

  return (
    <Card className="p-4 mb-6">
      <div className="flex items-start gap-3 mb-3">
        <StatusIndicator status={status as any} label={status} />
        <span className="ml-2 text-xs font-medium text-text-secondary">
          Independent verification
        </span>
      </div>

      {metricName && (
        <p className="text-xs text-text-muted mb-2">
          Metric: {metricName}
        </p>
      )}

      <div className="flex items-center justify-between mb-3">
        <div className="flex-1">
          <p className="text-[10px] text-text-muted uppercase tracking-wider">
            Primary (sandbox)
          </p>
          <p className="text-sm text-text">{formatValue(primaryValue)}</p>
        </div>
        <div className="flex-1">
          <p className="text-[10px] text-text-muted uppercase tracking-wider">
            Independent (DuckDB)
          </p>
          <p className="text-sm text-text">{formatValue(independentValue)}</p>
        </div>
      </div>

      {isErrorOrMismatch && explanation && (
        <div className="p-3 rounded-md bg-danger-soft border border-danger/30">
          <p className="text-xs text-danger">{explanation}</p>
        </div>
      )}

      {!isVerified && !isErrorOrMismatch && explanation && (
        <p className="text-xs text-text-muted">{explanation}</p>
      )}
    </Card>
  )
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'number') return value.toString()
  if (typeof value === 'boolean') return value ? 'true' : 'false'
  if (typeof value === 'string') return value
  return JSON.stringify(value)
}
