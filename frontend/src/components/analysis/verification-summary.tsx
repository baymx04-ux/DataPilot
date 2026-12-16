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
import { getStatusDisplay } from '../../lib/status'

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

  const display = getStatusDisplay(status)
  const isVerified = status === 'verified'
  const isErrorOrMismatch =
    status === 'mismatch' || status === 'verification_error'

  return (
    <Card className="p-4">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <StatusIndicator status={display.status} label={display.label} />
        <span className="text-xs font-medium text-text-secondary">
          Independent verification
        </span>
      </div>

      {metricName && (
        <p className="mb-3 text-xs text-text-muted">
          Metric checked: <span className="text-text-secondary">{metricName}</span>
        </p>
      )}

      <div className="mb-3 grid gap-3 sm:grid-cols-2">
        <div>
          <p className="text-xs font-medium text-text-secondary">
            Primary result (sandbox)
          </p>
          <p className="mt-0.5 break-words text-sm tabular-nums text-text">
            {formatValue(primaryValue)}
          </p>
        </div>
        <div>
          <p className="text-xs font-medium text-text-secondary">
            Independent check (DuckDB)
          </p>
          <p className="mt-0.5 break-words text-sm tabular-nums text-text">
            {formatValue(independentValue)}
          </p>
        </div>
      </div>

      {isErrorOrMismatch && explanation && (
        <div className="rounded-md border border-danger/30 bg-danger-soft p-3">
          <p className="text-xs text-danger">{explanation}</p>
        </div>
      )}

      {!isVerified && !isErrorOrMismatch && explanation && (
        <p className="text-xs text-text-secondary">{explanation}</p>
      )}
    </Card>
  )
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'number') {
    return value.toLocaleString(undefined, { maximumFractionDigits: 6 })
  }
  if (typeof value === 'boolean') return value ? 'True' : 'False'
  if (typeof value === 'string') return value
  return JSON.stringify(value)
}
