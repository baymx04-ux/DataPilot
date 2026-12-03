import { Card } from '../components/ui/card'

export default function HelpDocumentationPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-text">Help & Documentation</h1>
        <p className="text-text-muted">
          Learn how to use DataPilot.
        </p>
      </div>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Getting Started</h2>
          <ol className="list-decimal list-inside text-sm text-text space-y-3">
            <li>
              <span className="font-medium">Upload a CSV file</span> -
              Go to the Datasets page and drag-and-drop or browse for a CSV file.
            </li>
            <li>
              <span className="font-medium">Ask a question</span> -
              From the dataset detail page or dashboard, ask a question about your data in plain English.
            </li>
            <li>
              <span className="font-medium">Review results</span> -
              View the analysis answer, verification status, charts, and tables in the analysis workspace.
            </li>
          </ol>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Supported File Formats</h2>
          <ul className="list-disc list-inside text-sm text-text space-y-2">
            <li>CSV (comma-separated values) - up to 25 MB per file</li>
            <li>UTF-8 encoding recommended</li>
            <li>First row must contain column headers</li>
          </ul>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Verification</h2>
          <p className="text-sm text-text">
            DataPilot independently verifies analysis results using DuckDB to
            ensure accuracy. Verification status is shown for every analysis
            run so you can trust the results.
          </p>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Privacy & Security</h2>
          <ul className="list-disc list-inside text-sm text-text space-y-2">
            <li>Your data is processed locally in a sandboxed environment</li>
            <li>Generated analysis code never runs outside the sandbox</li>
            <li>No data is sent to external services except the AI model for planning</li>
            <li>Authentication uses secure HTTP-only cookies</li>
          </ul>
        </div>
      </Card>
    </div>
  )
}
