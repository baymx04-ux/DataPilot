import { Outlet, useLocation } from 'react-router-dom'
import { Link } from 'react-router-dom'
import { useState } from 'react'
import { X, LayoutDashboard, Database, Clock, Settings, HelpCircle } from 'lucide-react'
import TopBar from './TopBar'
import { IconButton } from '../ui/button'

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

const navItems = [
  { href: '/dashboard', label: 'Overview', icon: 'LayoutDashboard' },
  { href: '/datasets', label: 'Datasets', icon: 'Database' },
  { href: '/history', label: 'Analysis history', icon: 'Clock' },
]

const bottomItems = [
  { href: '/settings', label: 'Settings', icon: 'Settings' },
  { href: '/help', label: 'Help / documentation', icon: 'HelpCircle' },
]

export default function AppShell() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()

  return (
    <div className="flex h-screen bg-canvas text-text">
      {/* Mobile sidebar overlay */}
      <div
        className="fixed inset-0 z-20 bg-black/20 hidden md:hidden"
        onClick={() => setSidebarOpen(false)}
        aria-hidden="true"
      />

      {/* Mobile sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 w-60 bg-surface border-r border-border transform transition-transform duration-300 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        } md:relative md:translate-x-0 md:static md:inset-0 md:z-10 md:flex-shrink-0`}
        aria-label="Main navigation"
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-border">
          <img
            src="/logo/DataPilot_Logo.png"
            alt="DataPilot"
            className="h-8 w-auto"
          />
          <IconButton
            variant="ghost"
            onClick={() => setSidebarOpen(false)}
            aria-expanded={!sidebarOpen}
            aria-controls="mobile-sidebar"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </IconButton>
        </div>
        <nav className="px-2 py-2 space-y-1">
          {navItems.map((item) => {
            const active = location.pathname === item.href
            return (
              <Link
                key={item.href}
                to={item.href}
                onClick={() => setSidebarOpen(false)}
                className={`flex w-full items-center gap-3 px-3 py-2 rounded-md text-text-secondary transition-colors ${
                  active
                    ? 'bg-primary-soft text-primary'
                    : 'hover:bg-surface-muted hover:text-text'
                }`}
                aria-current={active ? 'page' : undefined}
              >
                {resolveIcon(item.icon)}
                <span className="text-sm font-medium">{item.label}</span>
              </Link>
            )
          })}
        </nav>
        <div className="mt-auto px-2 py-4 space-y-1 border-t border-border">
          {bottomItems.map((item) => {
            const active = location.pathname === item.href
            return (
              <Link
                key={item.href}
                to={item.href}
                onClick={() => setSidebarOpen(false)}
                className={`flex w-full items-center gap-3 px-3 py-2 rounded-md text-text-secondary transition-colors ${
                  active
                    ? 'bg-primary-soft text-primary'
                    : 'hover:bg-surface-muted hover:text-text'
                }`}
                aria-current={active ? 'page' : undefined}
              >
                {resolveIcon(item.icon)}
                <span className="text-sm font-medium">{item.label}</span>
              </Link>
            )
          })}
        </div>
      </aside>

      {/* Desktop sidebar */}
      <aside className="hidden md:flex w-60 border-r border-border bg-surface flex-shrink-0 z-10" aria-label="Main navigation">
        <div className="flex items-center gap-2 px-4 py-3 border-b border-border">
          <img
            src="/logo/DataPilot_Logo.png"
            alt="DataPilot"
            className="h-8 w-auto"
          />
        </div>
        <nav className="px-2 py-2 space-y-1">
          {navItems.map((item) => {
            const active = location.pathname === item.href
            return (
              <Link
                key={item.href}
                to={item.href}
                className={`flex items-center gap-3 px-3 py-2 rounded-md text-text-secondary transition-colors ${
                  active
                    ? 'bg-primary-soft text-primary'
                    : 'hover:bg-surface-muted hover:text-text'
                }`}
                aria-current={active ? 'page' : undefined}
              >
                {resolveIcon(item.icon)}
                <span className="text-sm font-medium">{item.label}</span>
              </Link>
            )
          })}
        </nav>
        <div className="mt-auto px-2 py-4 space-y-1 border-t border-border">
          {bottomItems.map((item) => {
            const active = location.pathname === item.href
            return (
              <Link
                key={item.href}
                to={item.href}
                className={`flex items-center gap-3 px-3 py-2 rounded-md text-text-secondary transition-colors ${
                  active
                    ? 'bg-primary-soft text-primary'
                    : 'hover:bg-surface-muted hover:text-text'
                }`}
                aria-current={active ? 'page' : undefined}
              >
                {resolveIcon(item.icon)}
                <span className="text-sm font-medium">{item.label}</span>
              </Link>
            )
          })}
        </div>
      </aside>

      <div className="flex flex-col flex-1 overflow-hidden">
        <TopBar
          onMenuToggle={() => setSidebarOpen((prev) => !prev)}
          pageTitle={location.pathname === '/datasets'
            ? 'Datasets'
            : location.pathname === '/history'
              ? 'Analysis history'
              : location.pathname === '/settings'
                ? 'Settings'
                : location.pathname === '/help'
                  ? 'Help & documentation'
                  : 'Overview'}
        />
        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
