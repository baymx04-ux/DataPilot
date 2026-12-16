import { Outlet, useLocation, NavLink } from 'react-router-dom'
import { useState } from 'react'
import { X, LayoutDashboard, Database, Clock, Settings, HelpCircle, LogOut } from 'lucide-react'
import TopBar from './TopBar'
import { useAuth } from '../../contexts/AuthContext'
import {
  PRIMARY_NAV_ITEMS,
  SECONDARY_NAV_ITEMS,
  getPageTitle,
  getPageSubtitle,
} from '../../config/pages'

const ICONS: Record<string, React.ElementType> = {
  LayoutDashboard,
  Database,
  Clock,
  Settings,
  HelpCircle,
  LogOut,
}

function resolveIcon(name: string): React.ReactNode {
  const Component = ICONS[name]
  return Component ? <Component className="w-4 h-4" aria-hidden="true" /> : null
}

const NavList = ({
  items,
  onItemClick,
  className = 'flex-1 px-2 py-2 overflow-y-auto space-y-1',
}: {
  items: typeof PRIMARY_NAV_ITEMS
  onItemClick: () => void
  className?: string
}) => (
  <nav className={className}>
    {items.map((item) => (
      <NavLink
        key={item.href}
        to={item.href}
        onClick={onItemClick}
        className={({ isActive }) =>
          `flex w-full items-center gap-3 px-3 py-2 rounded-md text-text-secondary transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${
            isActive
              ? 'bg-primary-soft text-primary'
              : 'hover:bg-surface-muted hover:text-text'
          }`
        }
      >
        {resolveIcon(item.icon)}
        <span className="text-sm font-medium whitespace-nowrap overflow-hidden text-ellipsis">
          {item.label}
        </span>
      </NavLink>
    ))}
  </nav>
)

export default function AppShell() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()
  const { logout } = useAuth()

  const handleLogout = async () => {
    await logout()
  }

  return (
    <div className="flex h-screen bg-canvas text-text">
      {/* Desktop Sidebar - always visible on md+, hidden on mobile */}
      <aside className="hidden md:flex w-60 shrink-0 bg-surface border-r border-border flex-col z-10" aria-label="Main navigation">
        <div className="flex items-center justify-between px-4 py-3 border-b border-border shrink-0">
          <img src="/logo/DataPilot_Logo.png" alt="DataPilot" className="h-10 w-auto shrink-0" />
        </div>
        <NavList items={PRIMARY_NAV_ITEMS} onItemClick={() => {}} />
        <div className="mt-auto pt-3 border-t border-border shrink-0">
          <NavList
            items={SECONDARY_NAV_ITEMS}
            onItemClick={() => {}}
            className="px-2 py-2 space-y-1"
          />
          <div className="px-2 pb-4">
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center gap-3 px-3 py-2 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <LogOut className="w-4 h-4" aria-hidden="true" />
              <span className="text-sm font-medium whitespace-nowrap overflow-hidden text-ellipsis">
                Sign out
              </span>
            </button>
          </div>
        </div>
      </aside>

      {/* Main content area - right of sidebar */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        <TopBar
          onMenuToggle={() => setSidebarOpen((prev) => !prev)}
          pageTitle={getPageTitle(location.pathname)}
          menuOpen={sidebarOpen}
        />
        <main className="flex-1 overflow-y-auto p-4 lg:p-6 min-w-0">
          {getPageSubtitle(location.pathname) && (
            <div className="mb-4">
              <p className="text-xs text-text-muted">{getPageSubtitle(location.pathname)}</p>
            </div>
          )}
          <Outlet />
        </main>
      </div>

      {/* Mobile Sidebar Drawer - only visible on mobile when open */}
      <aside
        id="mobile-navigation"
        className={`fixed inset-y-0 left-0 z-50 w-60 bg-surface border-r border-border flex flex-col transition-transform duration-300 md:hidden ${
          sidebarOpen ? 'translate-x-0 visible' : '-translate-x-full invisible'
        }`}
        aria-label="Main navigation"
        aria-hidden={!sidebarOpen}
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-border shrink-0">
          <img src="/logo/DataPilot_Logo.png" alt="DataPilot" className="h-10 w-auto shrink-0" />
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
            className="inline-flex items-center justify-center w-8 h-8 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
        <NavList
          items={PRIMARY_NAV_ITEMS}
          onItemClick={() => setSidebarOpen(false)}
        />
        <div className="border-t border-border pt-2 shrink-0">
          <NavList
            items={SECONDARY_NAV_ITEMS}
            onItemClick={() => setSidebarOpen(false)}
            className="px-2 py-2 space-y-1"
          />
          <div className="px-4 pb-4">
            <button
              type="button"
              onClick={() => {
                setSidebarOpen(false)
                void handleLogout()
              }}
              className="flex w-full items-center gap-3 px-3 py-2 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <LogOut className="w-4 h-4" aria-hidden="true" />
              <span className="text-sm font-medium whitespace-nowrap overflow-hidden text-ellipsis">
                Sign out
              </span>
            </button>
          </div>
        </div>
      </aside>

      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/20 backdrop-blur-sm md:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}
    </div>
  )
}
