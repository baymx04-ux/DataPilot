import { Card } from '../components/ui/card'

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-text">Settings</h1>
        <p className="text-text-muted">
          Configure your DataPilot preferences.
        </p>
      </div>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Application</h2>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text">Application name</p>
                <p className="text-xs text-text-muted">DataPilot</p>
              </div>
            </div>
          </div>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Data</h2>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text">Maximum upload size</p>
                <p className="text-xs text-text-muted">25 MB per file</p>
              </div>
              <span className="text-xs font-medium text-primary">25 MB</span>
            </div>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text">Supported formats</p>
                <p className="text-xs text-text-muted">CSV only</p>
              </div>
            </div>
          </div>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-sm font-semibold text-text mb-4">Analysis</h2>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text">Default AI model</p>
                <p className="text-xs text-text-muted">Used for generating analysis code</p>
              </div>
              <span className="text-xs font-medium text-primary">gemini-1.5-flash</span>
            </div>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text">Sandbox timeout</p>
                <p className="text-xs text-text-muted">Maximum execution time for analysis code</p>
              </div>
              <span className="text-xs font-medium text-primary">20 seconds</span>
            </div>
          </div>
        </div>
      </Card>
    </div>
  )
}
