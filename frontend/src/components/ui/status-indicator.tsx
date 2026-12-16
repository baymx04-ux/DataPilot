import type { ElementType } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  CircleDashed,
  Clock,
  MinusCircle,
  ShieldCheck,
  XCircle,
} from 'lucide-react'
import {
  getStatusDisplay,
  type StatusIndicatorStatus,
} from '../../lib/status'

export interface StatusIndicatorProps {
  status: StatusIndicatorStatus
  label?: string
}

interface StatusConfig {
  variant: 'success' | 'danger' | 'warning' | 'neutral'
  label: string
  icon: ElementType
}

const STATUS_CONFIG: Record<StatusIndicatorStatus, StatusConfig> = {
  verified: { variant: 'success', label: 'Verified', icon: ShieldCheck },
  ok: { variant: 'success', label: 'OK', icon: CheckCircle2 },
  mismatch: { variant: 'danger', label: 'Mismatch', icon: XCircle },
  verification_error: {
    variant: 'danger',
    label: 'Verification error',
    icon: AlertTriangle,
  },
  error: { variant: 'danger', label: 'Error', icon: XCircle },
  pending: { variant: 'warning', label: 'Pending', icon: Clock },
  warning: { variant: 'warning', label: 'Warning', icon: AlertTriangle },
  not_applicable: {
    variant: 'neutral',
    label: 'Not applicable',
    icon: MinusCircle,
  },
  unverified: { variant: 'neutral', label: 'Unverified', icon: CircleDashed },
}

const VARIANT_CLASSES: Record<StatusConfig['variant'], string> = {
  success: 'border-success/30 text-success bg-success-soft',
  danger: 'border-danger/40 text-danger bg-danger-soft',
  warning: 'border-warning/30 text-warning bg-warning-soft',
  neutral: 'border-border text-text-secondary bg-surface-muted',
}

export function StatusIndicator({ status, label }: StatusIndicatorProps) {
  const config = STATUS_CONFIG[status] ?? STATUS_CONFIG.unverified
  const Icon = config.icon
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs font-semibold whitespace-nowrap ${VARIANT_CLASSES[config.variant]}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{label ?? config.label}</span>
    </span>
  )
}

export interface AnalysisStatusProps {
  status: string | null | undefined
  details?: string
}

export function AnalysisStatus({ status, details }: AnalysisStatusProps) {
  const display = getStatusDisplay(status)
  return (
    <div className="flex flex-wrap items-center gap-2">
      <StatusIndicator status={display.status} label={display.label} />
      {details && <span className="text-xs text-text-muted">{details}</span>}
    </div>
  )
}
