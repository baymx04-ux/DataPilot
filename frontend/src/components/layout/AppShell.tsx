import { Outlet, useLocation, NavLink, Link } from 'react-router-dom'
import { useEffect, useState } from 'react'
import {
  X,
  LayoutDashboard,
  Database,
  Clock,
  Settings,
  HelpCircle,
  LogOut,
} from 'lucide-react'
import type { ElementType, ReactNode } from 'react'
import TopBar from './TopBar'
import { useAuth } from '../../contexts/AuthContext'
import {
  PRIMARY_NAV_ITEMS,
  SECONDARY_NAV_ITEMS,
  getPageConfig,
} from '../../config/pages'

const ICONS: Record<string, ElementType> = {
  LayoutDashboard,
  Database,
  Clock,
  Settings,
  HelpCircle,
  LogOut,
}

function resolveIcon(name: string): ReactNode {
  const Component = ICONS[name]
  return Component ? (
    <Component className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />
  ) : null
}

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  `flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${
    isActive
      ? 'bg-primary-soft text-primary-hover'
      : 'text-text-secondary hover:bg-surface-muted hover:text-text'
  }`

const NavList = ({
  items,
  onItemClick,
  className = 'flex-1 space-y-1 overflow-y-auto px-2 py-2',
}: {
  items: typeof PRIMARY_NAV_ITEMS
  onItemClick: () => void
  className?: string
}) => (
  <nav className={className} aria-label="Main navigation">
    {items.map((item) => (
      <NavLink
        key={item.href}
        to={item.href}
        onClick={onItemClick}
        className={navLinkClass}
      >
        {resolveIcon(item.icon)}
        <span className="truncate">{item.label}</span>
      </NavLink>
    ))}
  </nav>
)

export default function AppShell() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()
  const { logout } = useAuth()
  const pageConfig = getPageConfig(location.pathname)

  // Close the mobile drawer on navigation and with the Escape key.
  useEffect(() => {
    setSidebarOpen(false)
  }, [location.pathname])

  useEffect(() => {
    if (!sidebarOpen) return
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setSidebarOpen(false)
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [sidebarOpen])

  const handleLogout = async () => {
    setSidebarOpen(false)
    await logout()
  }

  return (
    <div className="flex h-dvh bg-canvas text-text">
      {/* Desktop sidebar */}
      <aside
        className="z-10 hidden w-[232px] shrink-0 flex-col border-r border-border bg-surface md:flex"
        aria-label="Main navigation"
      >
        <div className="flex shrink-0 items-center border-b border-border px-4 py-3">
          <Link
            to="/dashboard"
            className="inline-flex items-center rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            aria-label="DataPilot overview"
          >
            <img
              src="/logo/DataPilot_Logo.png"
              alt="DataPilot"
              className="h-9 w-auto shrink-0"
            />
          </Link>
        </div>
        <NavList items={PRIMARY_NAV_ITEMS} onItemClick={() => {}} />
        <div className="shrink-0 border-t border-border pt-3">
          <NavList
            items={SECONDARY_NAV_ITEMS}
            onItemClick={() => {}}
            className="space-y-1 px-2 py-2"
          />
          <div className="px-2 pb-4">
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm font-medium text-text-secondary transition-colors hover:bg-surface-muted hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <LogOut className="h-[18px] w-[18px]" aria-hidden="true" />
              <span>Sign out</span>
            </button>
          </div>
        </div>
      </aside>

      {/* Main content area */}
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <TopBar
          onMenuToggle={() => setSidebarOpen((prev) => !prev)}
          menuOpen={sidebarOpen}
        />
        <main className="min-w-0 flex-1 overflow-y-auto p-4 lg:p-6">
          <div className="mx-auto w-full max-w-[1440px]">
            {pageConfig && (
              <header className="mb-6">
                <h1 className="text-2xl font-semibold text-text">
                  {pageConfig.title}
                </h1>
                <p className="mt-1 text-sm text-text-muted">
                  {pageConfig.subtitle}
                </p>
              </header>
            )}
            <Outlet />
          </div>
        </main>
      </div>

      {/* Mobile navigation drawer */}
      <aside
        id="mobile-navigation"
        className={`fixed inset-y-0 left-0 z-50 flex w-[232px] flex-col border-r border-border bg-surface transition-transform duration-300 md:hidden ${
          sidebarOpen ? 'visible translate-x-0' : 'invisible -translate-x-full'
        }`}
        aria-label="Main navigation"
        aria-hidden={!sidebarOpen}
      >
        <div className="flex shrink-0 items-center justify-between border-b border-border px-4 py-3">
          <Link
            to="/dashboard"
            onClick={() => setSidebarOpen(false)}
            className="inline-flex items-center rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            aria-label="DataPilot overview"
          >
            <img
              src="/logo/DataPilot_Logo.png"
              alt="DataPilot"
              className="h-9 w-auto shrink-0"
            />
          </Link>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
            className="inline-flex h-8 w-8 items-center justify-center rounded-md text-text-secondary transition-colors hover:bg-surface-muted hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
        <NavList
          items={PRIMARY_NAV_ITEMS}
          onItemClick={() => setSidebarOpen(false)}
        />
        <div className="shrink-0 border-t border-border pt-2">
          <NavList
            items={SECONDARY_NAV_ITEMS}
            onItemClick={() => setSidebarOpen(false)}
            className="space-y-1 px-2 py-2"
          />
          <div className="px-2 pb-4">
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm font-medium text-text-secondary transition-colors hover:bg-surface-muted hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <LogOut className="h-[18px] w-[18px]" aria-hidden="true" />
              <span>Sign out</span>
            </button>
          </div>
        </div>
      </aside>

      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/25 backdrop-blur-sm md:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}
    </div>
  )
}
