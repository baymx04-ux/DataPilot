import { Link } from 'react-router-dom'
import { Upload, BarChart3, Menu } from 'lucide-react'

interface TopBarProps {
  onMenuToggle: () => void
}

export default function TopBar({ onMenuToggle }: TopBarProps) {
  return (
    <header className="flex items-center justify-between px-4 py-3 border-b border-border bg-surface">
      <div className="flex items-center gap-3">
        <button
          onClick={onMenuToggle}
          className="inline-flex items-center justify-center w-8 h-8 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors"
          aria-label="Toggle navigation"
          aria-expanded="false"
        >
          <Menu className="w-4 h-4" aria-hidden="true" />
        </button>
        <span className="text-sm font-semibold text-text">Overview</span>
      </div>
      <div className="flex items-center gap-3">
        <Link
          to="/datasets"
          className="inline-flex items-center gap-2 px-3 py-2 rounded-md border border-border bg-surface text-text text-sm font-medium hover:bg-surface-muted transition-colors"
        >
          <Upload className="w-3 h-3" aria-hidden="true" />
          <span>Upload CSV</span>
        </Link>
        <button className="w-8 h-8 rounded-full text-text-secondary hover:bg-surface-muted transition-colors" aria-label="View analytics">
          <BarChart3 className="w-4 h-4" aria-hidden="true" />
        </button>
      </div>
    </header>
  )
}
