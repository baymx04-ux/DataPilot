/**
 * MethodDetails component.
 *
 * Collapsible panel showing how the analysis was performed: assumptions,
 * limitations, steps taken, and columns used. Only shows sections that have
 * content - never fabricates method details.
 */

import { useState } from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'
import { Card } from '../../components/ui/card'

interface MethodDetailsProps {
  assumptions?: string[]
  limitations?: string[]
  steps?: string[]
  requiredColumns?: string[]
  intent?: string
  understoodQuestion?: string
}

export function MethodDetails({
  assumptions = [],
  limitations = [],
  steps = [],
  requiredColumns = [],
  intent,
  understoodQuestion,
}: MethodDetailsProps) {
  const [open, setOpen] = useState(false)

  const hasContent =
    assumptions.length > 0 ||
    limitations.length > 0 ||
    steps.length > 0 ||
    requiredColumns.length > 0

  if (!hasContent) return null

  return (
    <Card className="border border-border rounded-md p-4 bg-surface">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="flex w-full items-center justify-between gap-3 rounded-md text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
        aria-expanded={open}
      >
        <div className="flex items-center gap-2">
          {open ? (
            <ChevronDown
              className="h-4 w-4 text-text-muted"
              aria-hidden="true"
            />
          ) : (
            <ChevronRight
              className="h-4 w-4 text-text-muted"
              aria-hidden="true"
            />
          )}
          <span className="text-sm font-semibold text-text">
            How this was calculated
          </span>
        </div>
        <span className="text-xs text-text-muted">
          {open ? 'Collapse' : 'Expand'}
        </span>
      </button>

      {open && (
        <div className="mt-4 space-y-4">
          {understoodQuestion && (
            <div>
              <p className="text-xs font-medium text-text-secondary mb-1">
                Your question
              </p>
              <p className="text-sm text-text">{understoodQuestion}</p>
            </div>
          )}

          {intent && (
            <div>
              <p className="text-xs font-medium text-text-secondary mb-1">
                Analysis type
              </p>
              <p className="text-sm text-text">{intent}</p>
            </div>
          )}

          {requiredColumns.length > 0 && (
            <div>
              <p className="text-xs font-medium text-text-secondary mb-1">
                Columns used
              </p>
              <p className="text-sm text-text">
                {requiredColumns.join(', ')}
              </p>
            </div>
          )}

          {steps.length > 0 && (
            <div>
              <p className="text-xs font-medium text-text-secondary mb-1">
                Steps taken
              </p>
              <ol className="list-decimal list-inside text-sm text-text space-y-1">
                {steps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ol>
            </div>
          )}

          {assumptions.length > 0 && (
            <div>
              <p className="text-xs font-medium text-text-secondary mb-1">
                Assumptions
              </p>
              <ul className="list-disc list-inside text-sm text-text space-y-1">
                {assumptions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </div>
          )}

          {limitations.length > 0 && (
            <div className="p-3 rounded-md bg-warning-soft border border-warning/30">
              <p className="text-xs font-medium text-warning mb-1">
                Limitations
              </p>
              <ul className="list-disc list-inside text-xs text-warning">
                {limitations.map((l, i) => (
                  <li key={i}>{l}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </Card>
  )
}
