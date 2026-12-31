import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BriefcaseBusiness,
  Check,
  Menu,
  Moon,
  FileText,
  MailCheck,
  ShieldCheck,
  Sparkles,
  Sun,
  Target,
  X,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { applyTheme, getInitialTheme } from '../lib/theme'

export default function Landing() {
  const [menuOpen, setMenuOpen] = useState(false)
  const [theme, setTheme] = useState(getInitialTheme)

  useEffect(() => {
    applyTheme(theme)
  }, [theme])

  const toggleTheme = () => setTheme((current) => (current === 'dark' ? 'light' : 'dark'))
  const themeButton = (
    <button
      type="button"
      className="grid h-10 w-10 place-items-center rounded-full border border-slate-200 bg-white text-slate-600 shadow-sm transition hover:border-mint-400 dark:border-white/10 dark:bg-white/5 dark:text-slate-200"
      onClick={toggleTheme}
      aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
    >
      {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  )

  return (
    <div className="min-h-screen overflow-hidden bg-[#edf4f2] text-ink-900 transition-colors dark:bg-ink-950 dark:text-white">
      <header className="border-b border-white/70 bg-white/90 backdrop-blur-xl dark:border-white/10 dark:bg-ink-950/90">
        <div className="mx-auto flex h-20 max-w-7xl items-center px-5 sm:px-8">
          <Link to="/" className="flex items-center gap-3" aria-label="AI Job Applier home">
            <span className="grid h-11 w-11 place-items-center rounded-2xl bg-mint-300 text-ink-950 shadow-lg shadow-mint-400/20">
              <BriefcaseBusiness size={21} />
            </span>
            <div>
              <p className="text-lg font-extrabold leading-tight">AI Job Applier</p>
              <p className="text-[11px] font-semibold text-slate-400">Application copilot</p>
            </div>
          </Link>

          <nav className="ml-auto hidden items-center gap-7 text-sm font-semibold text-slate-600 dark:text-slate-300 md:flex" aria-label="Landing navigation">
            <a href="#workflow" className="transition hover:text-[#267a67]">How it works</a>
            <a href="#safety" className="transition hover:text-[#267a67]">Safety</a>
            <Link
              to="/login"
              className="rounded-xl border border-slate-200 px-5 py-2.5 text-ink-900 transition hover:border-mint-400 dark:border-white/10 dark:text-white"
            >
              Sign In
            </Link>
            <Link
              to="/signup"
              className="rounded-xl bg-mint-300 px-5 py-2.5 text-ink-950 shadow-lg shadow-mint-400/20 transition hover:bg-mint-400"
            >
              Get Started
            </Link>
            {themeButton}
          </nav>

          <div className="ml-auto flex items-center gap-2 md:hidden">
            {themeButton}
            <button
              type="button"
              className="grid h-11 w-11 place-items-center rounded-lg border border-slate-200 text-slate-600 dark:border-white/10 dark:text-slate-300"
              onClick={() => setMenuOpen((open) => !open)}
              aria-expanded={menuOpen}
              aria-label={menuOpen ? 'Close navigation' : 'Open navigation'}
            >
              {menuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
        </div>

        {menuOpen && (
          <nav className="border-t border-slate-100 px-5 py-4 dark:border-white/10 md:hidden" aria-label="Mobile landing navigation">
            <div className="flex flex-col gap-3 text-sm font-semibold">
              <a href="#workflow" className="rounded-lg px-3 py-2 hover:bg-slate-50 dark:hover:bg-white/5">How it works</a>
              <a href="#safety" className="rounded-lg px-3 py-2 hover:bg-slate-50 dark:hover:bg-white/5">Safety</a>
              <Link to="/login" className="rounded-lg px-3 py-2 text-[#267a67]">Sign In</Link>
              <Link to="/signup" className="rounded-lg bg-mint-300 px-3 py-2 text-center text-ink-950">Get Started</Link>
            </div>
          </nav>
        )}
      </header>

      <main className="relative mx-auto max-w-[1260px] px-5 py-14 sm:px-8 lg:min-h-[calc(100vh-80px)] lg:py-20">
        <div className="pointer-events-none absolute inset-0" aria-hidden="true">
          <div className="absolute left-[48%] top-[-30%] h-[500px] w-[500px] rounded-full bg-mint-300/10 blur-3xl" />
          <div className="absolute bottom-[-20%] right-[-15%] h-[380px] w-[380px] rounded-full bg-coral/10 blur-3xl" />
        </div>

        <section className="relative grid items-center gap-14 lg:grid-cols-[1.05fr_.95fr]">
          <div className="max-w-xl">
            <div className="mb-8 inline-flex items-center gap-2 rounded-full border border-mint-400/30 bg-mint-300/15 px-4 py-2 text-xs font-bold text-[#267a67] dark:text-mint-300">
              <Sparkles size={13} />
              Agentic applications · Human approval
            </div>

            <h1 className="text-5xl font-black leading-[1.02] tracking-[-0.055em] text-ink-900 dark:text-white sm:text-6xl">
              Apply smarter.
              <span className="block text-[#267a67] dark:text-mint-300">Stay in control.</span>
            </h1>

            <p className="mt-7 max-w-lg text-lg leading-8 text-slate-500 dark:text-slate-300">
              Turn job descriptions and screenshots into tailored applications—
              with profile-aware drafting, quality evaluation, and approval before sending.
            </p>

            <div className="mt-9 flex flex-wrap gap-3">
              <Link
                to="/profile"
                className="inline-flex h-12 items-center gap-2 rounded-xl bg-mint-300 px-5 text-sm font-bold text-ink-950 shadow-lg shadow-mint-400/20 transition hover:-translate-y-0.5 hover:bg-mint-400"
              >
                <FileText size={16} />
                Add Your Resume
                <ArrowRight size={16} />
              </Link>
              <Link
                to="/apply/new"
                className="inline-flex h-12 items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 text-sm font-bold text-ink-900 shadow-sm transition hover:border-mint-400 dark:border-white/10 dark:bg-white/5 dark:text-white"
              >
                <BriefcaseBusiness size={16} />
                New Application
              </Link>
            </div>

            <div className="mt-6 flex flex-wrap gap-5 text-sm text-slate-500 dark:text-slate-400">
              {['Human approval', 'Profile-grounded drafts', 'Dry-run safe'].map((item) => (
                <span key={item} className="flex items-center gap-1.5">
                  <Check size={14} className="text-mint-500" />
                  {item}
                </span>
              ))}
            </div>
          </div>

          <div className="relative min-h-[470px] lg:min-h-[520px]" aria-label="AI Job Applier workflow preview">
            <div className="absolute right-0 top-4 h-32 w-48 rounded-2xl border border-white/70 bg-white p-5 shadow-panel dark:border-white/10 dark:bg-ink-900">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-400">Evaluation</p>
              <div className="mt-3 flex items-end gap-2">
                <p className="text-4xl font-black text-ink-900 dark:text-white">8.6</p>
                <span className="mb-1 text-xs font-bold text-mint-500">/ 10</span>
              </div>
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-white/10">
                <div className="h-full w-[86%] rounded-full bg-mint-400" />
              </div>
            </div>

            <div className="absolute left-0 top-32 flex h-24 w-60 items-center gap-3 rounded-2xl border border-white/70 bg-white p-4 shadow-panel dark:border-white/10 dark:bg-ink-900 sm:left-8">
              <span className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl bg-mint-300/20 text-[#267a67] dark:text-mint-300">
                <Target size={20} />
              </span>
              <div>
                <p className="text-xs font-black text-ink-900 dark:text-white">Profile match</p>
                <p className="mt-1 text-[11px] leading-5 text-slate-400">Relevant skills and experience identified</p>
              </div>
            </div>

            <div className="absolute bottom-8 right-1 h-28 w-52 rounded-2xl border border-white/70 bg-white p-4 shadow-panel dark:border-white/10 dark:bg-ink-900 sm:right-8">
              <div className="flex items-center gap-2 text-xs font-black text-ink-900 dark:text-white">
                <MailCheck size={16} className="text-mint-500" />
                Email draft ready
              </div>
              <p className="mt-3 text-[11px] leading-5 text-slate-400">Review, edit, reject, or approve</p>
              <span className="mt-3 inline-flex rounded-full bg-mint-300/20 px-2 py-1 text-[10px] font-bold text-[#267a67] dark:text-mint-300">Awaiting approval</span>
            </div>

            <div className="absolute bottom-20 left-2 flex h-24 w-60 items-center gap-3 rounded-2xl border border-white/70 bg-white p-4 shadow-panel dark:border-white/10 dark:bg-ink-900 sm:left-8 lg:left-0">
              <span className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl bg-coral/15 text-[#b45d4e] dark:text-[#ffc1b6]">
                <ShieldCheck size={20} />
              </span>
              <div>
                <p className="text-xs font-black text-ink-900 dark:text-white">Safety guardrails</p>
                <p className="mt-1 text-[11px] leading-5 text-slate-400">Nothing is sent without your approval</p>
              </div>
            </div>
          </div>
        </section>

        <section id="workflow" className="relative mt-16 grid gap-4 sm:grid-cols-3">
          {[
            ['01', 'Extract', 'Paste job text or upload a screenshot.'],
            ['02', 'Match', 'Ground every draft in your verified profile.'],
            ['03', 'Approve', 'Review quality, edit, reject, or send.'],
          ].map(([number, title, description]) => (
            <article key={number} className="rounded-3xl border border-white/70 bg-white p-5 shadow-panel dark:border-white/10 dark:bg-ink-900">
              <span className="text-xs font-black text-mint-500">{number}</span>
              <h2 className="mt-3 font-bold text-ink-900 dark:text-white">{title}</h2>
              <p className="mt-1 text-sm leading-6 text-slate-500 dark:text-slate-400">{description}</p>
            </article>
          ))}
        </section>

        <section id="safety" className="sr-only">Safety: emails are never sent without approval.</section>
      </main>
    </div>
  )
}
