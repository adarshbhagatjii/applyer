import { Menu, Moon, Sun } from 'lucide-react'
import PropTypes from 'prop-types'
import { useDetailedHealth, useHealth } from '../../hooks/useHealth'

export default function Topbar({ theme, onThemeToggle, onMenuOpen }) {
  const health = useHealth()
  const detailedHealth = useDetailedHealth()
  const isHealthy = health.data?.status === 'ok' && health.data?.database_connected !== false
  const isDryRun = detailedHealth.data?.configuration?.dry_run === true

  return (
    <header className="sticky top-0 z-30 flex h-[4.25rem] items-center justify-between border-b border-slate-200/70 bg-white/80 px-4 backdrop-blur-xl dark:border-white/10 dark:bg-ink-950/85 sm:px-6 lg:px-8">
      <div className="flex items-center gap-3">
        <button
          type="button"
          className="rounded-xl p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10 lg:hidden"
          onClick={onMenuOpen}
          aria-label="Open navigation"
        >
          <Menu size={21} />
        </button>
        <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 dark:border-white/10 dark:bg-white/5 dark:text-slate-300">
          <span
            className={`h-2 w-2 rounded-full ${
              health.isError ? 'bg-coral' : isHealthy ? 'bg-mint-400' : 'bg-amber-400'
            }`}
            aria-hidden="true"
          />
          {health.isError ? 'Backend offline' : isHealthy ? 'Backend healthy' : 'Checking backend'}
        </div>
      </div>

      <div className="flex items-center gap-2">
        {isDryRun && (
          <span className="hidden rounded-full border border-coral/40 bg-coral/10 px-3 py-1.5 text-xs font-bold text-[#a94e40] dark:text-[#ffc1b6] sm:inline-flex">
            DRY RUN
          </span>
        )}
        <button
          type="button"
          className="grid h-10 w-10 place-items-center rounded-full border border-slate-200 bg-white text-slate-600 shadow-sm transition hover:border-mint-400 dark:border-white/10 dark:bg-white/5 dark:text-slate-200"
          onClick={onThemeToggle}
          aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
        >
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </div>
    </header>
  )
}

Topbar.propTypes = {
  theme: PropTypes.oneOf(['light', 'dark']).isRequired,
  onThemeToggle: PropTypes.func.isRequired,
  onMenuOpen: PropTypes.func.isRequired,
}
