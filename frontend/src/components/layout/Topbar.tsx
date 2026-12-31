import { Menu, Moon, Sun } from "lucide-react";
import { useDetailedHealth, useHealth } from "../../hooks/useHealth";
import type { Theme } from "../../types/theme";

interface TopbarProps {
  theme: Theme;
  onThemeToggle: () => void;
  onMenuOpen: () => void;
}

export default function Topbar({ theme, onThemeToggle, onMenuOpen }: TopbarProps) {
  const health = useHealth();
  const detailedHealth = useDetailedHealth();
  const isHealthy = health.data?.status === "ok" && health.data?.database_connected !== false;
  const isDryRun = detailedHealth.data?.configuration?.dry_run === true;

  return (
    <header className="sticky top-0 z-30 flex h-[4.25rem] items-center justify-between border-b border-pine-900/10 bg-white/85 px-4 backdrop-blur-xl dark:border-white/10 dark:bg-ink-950/90 sm:px-6 lg:px-8">
      <div className="flex items-center gap-3">
        <button
          type="button"
          className="grid h-10 w-10 place-items-center rounded-xl text-slate-600 transition hover:bg-pine-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-pine-600 dark:text-slate-300 dark:hover:bg-white/10 dark:focus-visible:outline-mint-200 lg:hidden"
          onClick={onMenuOpen}
          aria-label="Open navigation"
        >
          <Menu size={21} aria-hidden="true" />
        </button>
        <div className="flex items-center gap-2 rounded-full border border-pine-900/10 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 dark:border-white/10 dark:bg-white/5 dark:text-slate-300">
          <span
            className={`h-2 w-2 rounded-full ${
              health.isError ? "bg-coral" : isHealthy ? "bg-mint-400" : "bg-amber-400"
            }`}
            aria-hidden="true"
          />
          <span aria-live="polite">
            {health.isError ? "Backend offline" : isHealthy ? "Backend healthy" : "Checking backend"}
          </span>
        </div>
      </div>
      <div className="flex items-center gap-2">
        {isDryRun && (
          <span className="inline-flex rounded-full border border-pine-600/25 bg-pine-100 px-3 py-1.5 text-[10px] font-bold tracking-[0.12em] text-pine-900 dark:border-mint-200/20 dark:bg-mint-200/10 dark:text-mint-200 sm:text-xs">
            DRY RUN
          </span>
        )}
        <button
          type="button"
          className="grid h-10 w-10 place-items-center rounded-full border border-pine-900/10 bg-white text-slate-600 shadow-sm transition hover:border-mint-400 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-pine-600 dark:border-white/10 dark:bg-white/5 dark:text-slate-200 dark:focus-visible:outline-mint-200"
          onClick={onThemeToggle}
          aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
        >
          {theme === "dark" ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
        </button>
      </div>
    </header>
  );
}
