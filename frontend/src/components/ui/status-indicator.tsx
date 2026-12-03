export interface StatusIndicatorProps {
  status: 'verified' | 'mismatch' | 'not_applicable' | 'unverified' | 'verification_error' | 'ok' | 'error' | 'pending' | 'warning'
  label?: string
}

const statusConfig: Record<string, { variant: string; label: string }> = {
  verified: { variant: 'success', label: 'Verified' },
  mismatch: { variant: 'danger', label: 'Mismatch' },
  not_applicable: { variant: 'default', label: 'Not applicable' },
  unverified: { variant: 'default', label: 'Unverified' },
  verification_error: { variant: 'danger', label: 'Verification error' },
  ok: { variant: 'success', label: 'OK' },
  error: { variant: 'danger', label: 'Error' },
  pending: { variant: 'warning', label: 'Pending' },
  warning: { variant: 'warning', label: 'Warning' },
}

export function StatusIndicator({
  status,
  label,
}: StatusIndicatorProps) {
  const config = statusConfig[status] || statusConfig['unverified']
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2.5 py-0.5 text-xs font-semibold border border-transparent ${
        config.variant === 'success'
          ? 'border-success/30 text-success bg-success-soft'
          : config.variant === 'danger'
            ? 'border-danger/50 text-danger bg-danger-soft'
            : config.variant === 'warning'
              ? 'border-warning/30 text-warning bg-warning-soft'
              : 'border-border text-text-secondary bg-surface-muted'
      }`}
      aria-label={label || config.label}
      title={label}
    >
      <span
        className="mr-1.5"
        aria-hidden="true"
      >
        {config.variant === 'success' ? '●' : config.variant === 'danger' ? '●' : '○'}
      </span>
      {label || config.label}
    </span>
  )
}

export interface AnalysisStatusProps {
  status: string
  details?: string
}

export function AnalysisStatus({ status, details }: AnalysisStatusProps) {
  return (
    <div className="flex items-center gap-2">
      <StatusIndicator status={status as any} label={status} />
      {details && (
        <span className="text-xs text-text-muted">{details}</span>
      )}
    </div>
  )
}
