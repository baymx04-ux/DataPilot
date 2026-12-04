import { Outlet, useLocation } from 'react-router-dom'
import { NavLink } from 'react-router-dom'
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
}

function resolveIcon(name: string): React.ReactNode {
  const Component = ICONS[name]
  return Component ? <Component className="w-4 h-4" aria-hidden="true" /> : null
}

const NavList = ({ items, onItemClick }: { items: typeof PRIMARY_NAV_ITEMS; onItemClick: () => void }) => (
  <nav className="flex-1 px-2 py-2 overflow-y-auto space-y-1">
    {items.map((item) => (
      <NavLink
        key={item.href}
        to={item.href}
        onClick={onItemClick}
        className={({ isActive }) =>
          `flex w-full items-center gap-3 px-3 py-2 rounded-md text-text-secondary transition-colors ${
            isActive
              ? 'bg-primary-soft text-primary'
              : 'hover:bg-surface-muted hover:text-text'
          }`}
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
          <img
            src="/logo/DataPilot_Logo.png"
            alt="DataPilot"
            className="h-10 w-auto shrink-0"
          />
        </div>
        <NavList items={PRIMARY_NAV_ITEMS} onItemClick={() => {}} />
        <div className="mt-auto px-2 py-4 space-y-1 border-t border-border shrink-0">
          <NavList items={SECONDARY_NAV_ITEMS} onItemClick={() => {}} />
          <NavLink
            to="/logout"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 px-3 py-2 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors"
          >
            <LogOut className="w-4 h-4" aria-hidden="true" />
            <span className="text-sm font-medium whitespace-nowrap overflow-hidden text-ellipsis">
              Sign out
            </span>
          </NavLink>
        </div>
      </aside>

      {/* Main content area - right of sidebar */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        <TopBar
          onMenuToggle={() => setSidebarOpen((prev) => !prev)}
          pageTitle={getPageTitle(location.pathname)}
        />
        <main className="flex-1 overflow-y-auto p-4 lg:p-6 min-w-0">
          {getPageSubtitle(location.pathname) && (
            <div className="mb-4">
              <p className="text-xs text-text-muted">
                {getPageSubtitle(location.pathname)}
              </p>
            </div>
          )}
          <Outlet />
        </main>
      </div>

      {/* Mobile Sidebar Drawer - only visible on mobile when open */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-60 bg-surface border-r border-border transform transition-transform duration-300 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
        aria-label="Main navigation"
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-border shrink-0">
          <img
            src="/logo/DataPilot_Logo.png"
            alt="DataPilot"
            className="h-10 w-auto shrink-0"
          />
          <button
            onClick={() => setSidebarOpen(false)}
            className="inline-flex items-center justify-center w-8 h-8 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
        <NavList items={PRIMARY_NAV_ITEMS} onItemClick={() => setSidebarOpen(false)} />
        <div className="mt-auto px-2 py-4 space-y-1 border-t border-border shrink-0">
          <NavList items={SECONDARY_NAV_ITEMS} onItemClick={() => setSidebarOpen(false)} />
          <NavLink
            to="/logout"
            onClick={() => {
              setSidebarOpen(false)
              handleLogout()
            }}
            className="flex w-full items-center gap-3 px-3 py-2 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors"
          >
            <LogOut className="w-4 h-4" aria-hidden="true" />
            <span className="text-sm font-medium whitespace-nowrap overflow-hidden text-ellipsis">
              Sign out
            </span>
          </NavLink>
        </div>
      </aside>

      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/20 backdrop-blur-sm"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}
    </div>
  )
}
