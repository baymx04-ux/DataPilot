/**
 * Human-readable display metadata for backend status values.
 *
 * Backends return raw machine values such as `not_applicable`,
 * `verification_error`, `uploaded`, or `needs_clarification`. Every status
 * rendered in the UI should go through this helper so labels are consistent
 * and never shown in raw lowercase form.
 */

export type StatusIndicatorStatus =
  | 'verified'
  | 'mismatch'
  | 'not_applicable'
  | 'unverified'
  | 'verification_error'
  | 'ok'
  | 'error'
  | 'pending'
  | 'warning'

export interface StatusDisplay {
  status: StatusIndicatorStatus
  label: string
}

const STATUS_DISPLAY: Record<string, StatusDisplay> = {
  // Verification statuses
  verified: { status: 'verified', label: 'Verified' },
  mismatch: { status: 'mismatch', label: 'Mismatch' },
  not_applicable: { status: 'not_applicable', label: 'Not applicable' },
  unverified: { status: 'unverified', label: 'Unverified' },
  verification_error: {
    status: 'verification_error',
    label: 'Verification error',
  },
  // Dataset statuses
  uploaded: { status: 'ok', label: 'Uploaded' },
  // Analysis run statuses
  queued: { status: 'pending', label: 'Queued' },
  pending: { status: 'pending', label: 'Pending' },
  running: { status: 'pending', label: 'Running' },
  processing: { status: 'pending', label: 'Processing' },
  completed: { status: 'ok', label: 'Completed' },
  failed: { status: 'error', label: 'Failed' },
  error: { status: 'error', label: 'Error' },
  blocked: { status: 'warning', label: 'Blocked' },
  needs_clarification: { status: 'warning', label: 'Needs clarification' },
  // Generic
  ok: { status: 'ok', label: 'OK' },
  success: { status: 'ok', label: 'Success' },
  warning: { status: 'warning', label: 'Warning' },
}

/** Display metadata for a known status value; unknown values degrade safely. */
export function getStatusDisplay(raw: string | null | undefined): StatusDisplay {
  if (!raw) {
    return { status: 'unverified', label: 'No analysis' }
  }
  const normalized = raw.trim().toLowerCase()
  if (!normalized) {
    return { status: 'unverified', label: 'No analysis' }
  }
  const known = STATUS_DISPLAY[normalized]
  if (known) return known
  // Unknown backend values: sentence-case the raw token for display.
  return {
    status: 'unverified',
    label: normalized.replace(/_/g, ' '),
  }
}

/** Human-readable label for a backend status value. */
export function getStatusLabel(raw: string | null | undefined): string {
  return getStatusDisplay(raw).label
}
