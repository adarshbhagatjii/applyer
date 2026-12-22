import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar.tsx";
import Topbar from "./Topbar.tsx";
import type { Theme } from "../../types/theme";

function getInitialTheme(): Theme {
  const savedTheme = localStorage.getItem("ai-job-applier-theme");
  if (savedTheme === "light" || savedTheme === "dark") {
    return savedTheme;
  }
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export default function AppShell() {
  const [theme, setTheme] = useState<Theme>(getInitialTheme);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    localStorage.setItem("ai-job-applier-theme", theme);
  }, [theme]);

  function closeMobileNavigation() {
    setMobileOpen(false);
  }

  return (
    <div className="min-h-screen bg-[#f5f8f3] text-ink-900 transition-colors dark:bg-ink-950 dark:text-slate-100">
      <a
        href="#main-content"
        className="sr-only z-[200] rounded-lg bg-mint-300 px-4 py-2 font-bold text-ink-950 focus:not-sr-only focus:fixed focus:left-4 focus:top-4"
      >
        Skip to main content
      </a>
      <Sidebar mobileOpen={mobileOpen} onMobileClose={closeMobileNavigation} />
      {mobileOpen && (
        <button
          type="button"
          className="fixed inset-0 z-40 bg-ink-950/50 backdrop-blur-sm lg:hidden"
          aria-label="Close navigation"
          onClick={closeMobileNavigation}
        />
      )}
      <div className="lg:pl-64">
        <Topbar
          theme={theme}
          onThemeToggle={() =>
            setTheme((currentTheme) => (currentTheme === "dark" ? "light" : "dark"))
          }
          onMenuOpen={() => setMobileOpen(true)}
        />
        <main
          className="min-h-[calc(100vh-4.25rem)] px-4 py-6 sm:px-6 lg:px-8"
          id="main-content"
        >
          <Outlet />
        </main>
      </div>
    </div>
  );
}
