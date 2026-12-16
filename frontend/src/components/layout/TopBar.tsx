import { Menu, LogOut } from 'lucide-react'
import { IconButton } from '../ui/button'
import { useAuth } from '../../contexts/AuthContext'

interface TopBarProps {
  onMenuToggle: () => void
  menuOpen?: boolean
}

export default function TopBar({ onMenuToggle, menuOpen = false }: TopBarProps) {
  const { user, logout } = useAuth()

  const handleLogout = async () => {
    await logout()
  }

  return (
    <header className="flex shrink-0 items-center justify-between gap-3 border-b border-border bg-surface px-4 py-2.5 lg:px-6">
      <div className="flex min-w-0 items-center gap-2">
        <IconButton
          variant="ghost"
          onClick={onMenuToggle}
          aria-label="Open navigation"
          aria-expanded={menuOpen}
          aria-controls="mobile-navigation"
          className="md:hidden"
        >
          <Menu className="h-5 w-5" aria-hidden="true" />
        </IconButton>
        <span className="text-sm font-semibold text-text md:hidden">
          DataPilot
        </span>
      </div>
      <div className="flex min-w-0 items-center gap-2">
        {user?.email && (
          <span
            className="hidden min-w-0 items-center gap-2 text-sm text-text-secondary md:inline-flex"
            title={user.email}
          >
            <span className="truncate max-w-[220px]">{user.email}</span>
          </span>
        )}
        <IconButton
          variant="ghost"
          onClick={handleLogout}
          aria-label="Sign out"
          title="Sign out"
        >
          <LogOut className="h-4 w-4" aria-hidden="true" />
        </IconButton>
      </div>
    </header>
  )
}
