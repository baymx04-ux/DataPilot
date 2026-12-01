import { Link, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  Database,
  Clock,
  Settings,
  HelpCircle,
} from 'lucide-react'

const ICONS: Record<string, React.ElementType> = {
  LayoutDashboard,
  Database,
  Clock,
  Settings,
  HelpCircle,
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

export default function Sidebar() {
  const location = useLocation()
  const resolveIcon = (name: string) => {
    const Component = ICONS[name]
    return Component ? <Component className="w-4 h-4" /> : null
  }

  return (
    <aside className="w-60 border-r border-border bg-surface flex-shrink-0 z-10">
      <div className="flex items-center gap-2 px-4 py-3">
        <span className="text-primary font-semibold tracking-tight">
          DataPilot
        </span>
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
            >
              {resolveIcon(item.icon)}
              <span className="text-sm font-medium">{item.label}</span>
            </Link>
          )
        })}
      </div>
    </aside>
  )
}
