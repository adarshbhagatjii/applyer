import { useEffect, useState } from 'react'
import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import Topbar from './Topbar'
import { applyTheme, getInitialTheme } from '../../lib/theme'

export default function AppShell() {
  const [theme, setTheme] = useState(getInitialTheme)
  const [mobileOpen, setMobileOpen] = useState(false)

  useEffect(() => {
    applyTheme(theme)
  }, [theme])

  return (
    <div className="min-h-screen bg-[#edf4f2] text-ink-900 transition-colors dark:bg-ink-950 dark:text-slate-100">
      <a
        href="#main-content"
        className="sr-only z-[200] rounded-lg bg-mint-300 px-4 py-2 font-bold text-ink-950 focus:not-sr-only focus:fixed focus:left-4 focus:top-4"
      >
        Skip to main content
      </a>
      <Sidebar mobileOpen={mobileOpen} onMobileClose={() => setMobileOpen(false)} />

      {mobileOpen && (
        <button
          type="button"
          className="fixed inset-0 z-40 bg-ink-950/50 backdrop-blur-sm lg:hidden"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <div className="lg:pl-64">
        <Topbar
          theme={theme}
          onThemeToggle={() => setTheme((current) => (current === 'dark' ? 'light' : 'dark'))}
          onMenuOpen={() => setMobileOpen(true)}
        />
        <main className="min-h-[calc(100vh-4.25rem)] px-4 py-6 sm:px-6 lg:px-8" id="main-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
