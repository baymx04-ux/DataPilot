import { NavLink } from 'react-router-dom'
import { Upload, Menu, LogOut, Mail } from 'lucide-react'
import { IconButton } from '../ui/button'
import { UploadCSV } from '../upload/UploadCSV'
import { useAuth } from '../../contexts/AuthContext'

interface TopBarProps {
  onMenuToggle: () => void
  pageTitle?: string
}

export default function TopBar({ onMenuToggle, pageTitle }: TopBarProps) {
  const { user, logout } = useAuth()

  const handleLogout = async () => {
    await logout()
  }

  return (
    <header className="flex items-center justify-between px-4 py-3 border-b border-border bg-surface">
      <div className="flex items-center gap-3">
        <IconButton
          variant="ghost"
          onClick={onMenuToggle}
          aria-label="Toggle navigation"
          aria-expanded="false"
        >
          <Menu className="w-4 h-4" aria-hidden="true" />
        </IconButton>
        {pageTitle && (
          <span className="text-sm font-semibold text-text">{pageTitle}</span>
        )}
      </div>
      <div className="flex items-center gap-3">
        <NavLink
          to="/datasets"
          className="inline-flex items-center gap-2 px-3 py-2 rounded-md border border-border bg-surface text-text text-sm font-medium hover:bg-surface-muted transition-colors"
        >
          <Upload className="w-3 h-3" aria-hidden="true" />
          <span>Upload CSV</span>
        </NavLink>
        <UploadCSV variant="compact" maxSizeMB={25} />
        <div className="flex items-center gap-2">
          <div className="hidden md:flex items-center gap-2 px-3 py-2 rounded-md border border-border bg-surface text-text text-sm font-medium hover:bg-surface-muted transition-colors">
            <Mail className="w-3 h-3" aria-hidden="true" />
            <span className="truncate max-w-[120px]">{user?.email}</span>
          </div>
          <IconButton
            variant="ghost"
            onClick={handleLogout}
            aria-label="Sign out"
          >
            <LogOut className="w-4 h-4" aria-hidden="true" />
          </IconButton>
        </div>
      </div>
    </header>
  )
}
