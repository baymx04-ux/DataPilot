/**
 * Page configuration - single source of truth for page naming,
 * routing, subtitles, and icons.
 *
 * Used by AppShell sidebar, page header, and page components to
 * keep labels consistent across the UI.
 */

export interface PageConfig {
  href: string
  label: string          // Sidebar label
  title: string          // Page heading
  subtitle: string       // Short description under title
  icon: string           // Lucide icon name
  group: 'primary' | 'secondary'
}

export const PAGE_CONFIG: PageConfig[] = [
  {
    href: '/dashboard',
    label: 'Overview',
    title: 'Overview',
    subtitle: 'Your datasets and recent analyses in one place.',
    icon: 'LayoutDashboard',
    group: 'primary',
  },
  {
    href: '/datasets',
    label: 'Datasets',
    title: 'Datasets',
    subtitle: 'Upload and manage your CSV datasets.',
    icon: 'Database',
    group: 'primary',
  },
  {
    href: '/history',
    label: 'Analysis history',
    title: 'Analysis history',
    subtitle: 'Review your previous questions and results.',
    icon: 'Clock',
    group: 'primary',
  },
  {
    href: '/settings',
    label: 'Settings',
    title: 'Settings',
    subtitle: 'Manage your account and view application limits.',
    icon: 'Settings',
    group: 'secondary',
  },
  {
    href: '/help',
    label: 'Help & documentation',
    title: 'Help & documentation',
    subtitle: 'Learn how DataPilot analyses and verifies your data.',
    icon: 'HelpCircle',
    group: 'secondary',
  },
]

export function getPageConfig(href: string): PageConfig | undefined {
  return PAGE_CONFIG.find((p) => p.href === href)
}

export function getPageTitle(href: string): string {
  const config = getPageConfig(href)
  return config ? config.title : 'DataPilot'
}

export function getPageSubtitle(href: string): string {
  const config = getPageConfig(href)
  return config ? config.subtitle : ''
}

export const PRIMARY_NAV_ITEMS = PAGE_CONFIG.filter((p) => p.group === 'primary')
export const SECONDARY_NAV_ITEMS = PAGE_CONFIG.filter((p) => p.group === 'secondary')
