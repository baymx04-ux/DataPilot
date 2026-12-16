import { useCallback, useEffect, useState } from 'react'
import { configApi, handleConfigError, type PublicConfig } from '../api/config'
import { Card } from '../components/ui/card'
import { ErrorState } from '../components/ui/error-state'
import { SkeletonText } from '../components/ui/skeleton'

const VERIFICATION_STATUSES = [
  {
    label: 'Verified',
    description:
      'An independent calculation was performed and matched the analysis result within the allowed tolerance.',
  },
  {
    label: 'Mismatch',
    description:
      'The independent calculation did not match the analysis result. Treat the number with caution.',
  },
  {
    label: 'Unverified',
    description:
      'No independent calculation was completed for this result.',
  },
  {
    label: 'Not applicable',
    description:
      'The result is not eligible for the available verification method.',
  },
  {
    label: 'Verification error',
    description:
      'The verification process itself failed while checking the result.',
  },
]

export default function HelpDocumentationPage() {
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
      <div className="space-y-6" role="status" aria-label="Loading help">
        {[0, 1].map((index) => (
          <Card key={index}>
            <div className="space-y-4 p-6">
              <SkeletonText lines={3} />
            </div>
          </Card>
        ))}
      </div>
    )
  }

  if (error || !config) {
    return (
      <ErrorState
        title="Unable to load help"
        description="The application limits could not be loaded."
        error={error ?? undefined}
        onRetry={loadConfig}
      />
    )
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="p-6">
          <h2 className="mb-4 text-base font-semibold text-text">
            Getting started
          </h2>
          <ol className="list-inside list-decimal space-y-3 text-sm text-text">
            <li>
              <span className="font-medium">Upload a CSV file.</span> Go to
              Datasets or Overview and drag and drop a file, or browse to
              select one.
            </li>
            <li>
              <span className="font-medium">Ask a question.</span> Open a
              dataset and ask about your data in plain English.
            </li>
            <li>
              <span className="font-medium">Review the result.</span> Inspect
              the answer, verification status, chart, table and method details
              in the analysis workspace.
            </li>
          </ol>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="mb-4 text-base font-semibold text-text">
            Supported file formats
          </h2>
          <ul className="list-inside list-disc space-y-2 text-sm text-text">
            <li>
              CSV (comma-separated values), up to {config.max_upload_size_mb} MB
              per file
            </li>
            <li>
              Up to {config.max_csv_rows.toLocaleString()} rows and{' '}
              {config.max_csv_columns.toLocaleString()} columns
            </li>
            <li>UTF-8 encoding is recommended</li>
            <li>The first row must contain column headers</li>
          </ul>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="mb-3 text-base font-semibold text-text">
            How verification works
          </h2>
          <p className="mb-4 text-sm text-text">
            Where a result can be checked independently, DataPilot recalculates
            the key metric with DuckDB and compares it with the analysis
            output. Execution alone never counts as verification, and not
            every result is eligible for an independent check. The status
            shown on each result reflects what was actually checked.
          </p>
          <dl className="space-y-3">
            {VERIFICATION_STATUSES.map((item) => (
              <div key={item.label}>
                <dt className="text-sm font-medium text-text">{item.label}</dt>
                <dd className="text-sm text-text-secondary">
                  {item.description}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="mb-4 text-base font-semibold text-text">
            Privacy and security
          </h2>
          <ul className="list-inside list-disc space-y-2 text-sm text-text">
            <li>
              Your uploaded files and analysis results are stored in your own
              DataPilot account and are not shared with other users.
            </li>
            <li>
              Generated analysis code runs only inside an isolated, restricted
              sandbox without network access — never inside the application
              server.
            </li>
            <li>
              To plan and write analysis code, DataPilot sends your question,
              the dataset schema and a small bounded set of sample values to
              the configured AI model. Full CSV files are not sent to the AI
              model.
            </li>
            <li>
              Authentication uses secure HTTP-only cookies, and state-changing
              requests are protected against cross-site request forgery.
            </li>
          </ul>
        </div>
      </Card>
    </div>
  )
}
