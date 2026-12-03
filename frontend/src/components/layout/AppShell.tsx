import { Outlet, useLocation } from 'react-router-dom'
import { NavLink } from 'react-router-dom'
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
      {/* Sidebar - fixed width, full height, left side */}
      <aside className="hidden md:flex w-60 shrink-0 bg-surface border-r border-border flex-col z-10" aria-label="Main navigation">
        <div className="flex items-center justify-between px-4 py-3 border-b border-border shrink-0">
          <img
            src="/logo/DataPilot_Logo.png"
            alt="DataPilot"
            className="h-8 w-auto shrink-0"
          />
          <IconButton
            variant="ghost"
            onClick={() => setSidebarOpen(false)}
            aria-hidden="true"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </IconButton>
        </div>
        <nav className="flex-1 px-2 py-2 overflow-y-auto space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              onClick={() => setSidebarOpen(false)}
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
        <div className="mt-auto px-2 py-4 space-y-1 border-t border-border shrink-0">
          {bottomItems.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              onClick={() => setSidebarOpen(false)}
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
        </div>
      </aside>

      {/* Mobile sidebar overlay - only visible on small screens */}
      <div
        className="fixed inset-0 z-40 bg-black/20 hidden md:hidden"
        onClick={() => setSidebarOpen(false)}
        aria-hidden="true"
      />

      {/* Mobile sidebar drawer */}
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
            className="h-8 w-auto shrink-0"
          />
          <button
            onClick={() => setSidebarOpen(false)}
            className="inline-flex items-center justify-center w-8 h-8 rounded-md text-text-secondary hover:bg-surface-muted hover:text-text transition-colors"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
        <nav className="flex-1 px-2 py-2 overflow-y-auto space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              onClick={() => setSidebarOpen(false)}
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
        <div className="mt-auto px-2 py-4 space-y-1 border-t border-border shrink-0">
          {bottomItems.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              onClick={() => setSidebarOpen(false)}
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
        </div>
      </aside>

      {/* Main content area - right of sidebar */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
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
        <main className="flex-1 overflow-y-auto p-4 lg:p-6 min-w-0">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
