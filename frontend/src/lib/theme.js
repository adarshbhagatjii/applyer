export function getInitialTheme() {
  const saved = typeof localStorage !== 'undefined' ? localStorage?.getItem?.('ai-job-applier-theme') : null
  if (saved === 'dark' || saved === 'light') return saved
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function applyTheme(theme) {
  document.documentElement.classList.toggle('dark', theme === 'dark')
  if (typeof localStorage !== 'undefined') {
    localStorage?.setItem?.('ai-job-applier-theme', theme)
  }
}
