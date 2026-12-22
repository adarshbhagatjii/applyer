import { Link } from 'react-router-dom'
import { Activity, CheckCircle2, Clock3, Mail, Plus, Send, XCircle } from 'lucide-react'
import { useApplications } from '../hooks/useApplications'
import { useDetailedHealth } from '../hooks/useHealth'
import StatCard from '../components/dashboard/StatCard'
import Card from '../components/ui/Card'
import Button from '../components/ui/Button'
import StatusBadge from '../components/ui/StatusBadge'
import Skeleton from '../components/ui/Skeleton'
import EmptyState from '../components/ui/EmptyState'
import HistoryTable from '../components/history/HistoryTable'
import { formatDate } from '../lib/formatters'
import { getApiErrorMessage } from '../lib/errors'

export default function Dashboard() {
  const applicationsQuery = useApplications({ limit: 100, offset: 0 })
  const healthQuery = useDetailedHealth()
  const items = Array.isArray(applicationsQuery.data) ? applicationsQuery.data : []
  const total = items.length
  const sent = items.filter((item) => item?.was_sent || ['sent', 'dry_run_sent'].includes(item?.status)).length
  const pending = items.filter((item) => item?.status === 'awaiting_approval').length
  const rejected = items.filter((item) => item?.status === 'rejected').length
  const today = new Date().toISOString().slice(0, 10)
  const sentToday = items.filter((item) => item?.sent_at?.slice(0, 10) === today).length
  const dailyLimit = healthQuery.data?.configuration?.max_emails_per_day ?? 20
  const dryRun = healthQuery.data?.configuration?.dry_run === true
  const recent = [...items].sort((a, b) => new Date(b?.created_at ?? 0) - new Date(a?.created_at ?? 0)).slice(0, 5)
  const pendingItems = items.filter((item) => item?.status === 'awaiting_approval').slice(0, 5)

  if (applicationsQuery.isLoading || healthQuery.isLoading) {
    return (
      <div className="space-y-5" aria-busy="true" aria-label="Loading dashboard">
        <Skeleton className="h-16 w-72" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          {Array.from({ length: 5 }).map((_, index) => <Skeleton key={index} className="h-32" />)}
        </div>
        <Skeleton className="h-80 w-full" />
      </div>
    )
  }

  if (applicationsQuery.isError) {
    return (
      <EmptyState
        title="Dashboard unavailable"
        description={getApiErrorMessage(applicationsQuery.error)}
        action={<Button variant="secondary" onClick={() => applicationsQuery.refetch()}>Try again</Button>}
      />
    )
  }

  return (
    <section aria-labelledby="dashboard-heading" className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-mint-500">Overview</p>
          <h1 id="dashboard-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Dashboard</h1>
        </div>
        <Link to="/apply/new" className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-mint-300 px-4 text-sm font-bold text-ink-950 shadow-lg shadow-mint-400/20">
          <Plus size={17} />
          New Application
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard label="Total" value={total} icon={Activity} tone="slate" />
        <StatCard label="Sent" value={sent} icon={Send} tone="mint" />
        <StatCard label="Pending" value={pending} icon={Clock3} tone="amber" />
        <StatCard label="Rejected" value={rejected} icon={XCircle} tone="coral" />
        <Card className="p-5">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-xs font-bold uppercase tracking-wide text-slate-400">Emails today</p>
              <p className="mt-2 text-3xl font-bold text-ink-900 dark:text-white">{sentToday} <span className="text-sm text-slate-400">/ {dailyLimit}</span></p>
            </div>
            <span className="grid h-10 w-10 place-items-center rounded-2xl bg-slate-100 text-slate-600 dark:bg-white/10 dark:text-slate-300">
              <Mail size={18} />
            </span>
          </div>
          <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-white/10">
            <div className="h-full rounded-full bg-mint-400" style={{ width: `${Math.min((sentToday / dailyLimit) * 100, 100)}%` }} />
          </div>
        </Card>
      </div>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.5fr)_minmax(280px,0.5fr)]">
        <Card className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4 dark:border-white/10">
            <div>
              <h2 className="font-bold text-ink-900 dark:text-white">Recent applications</h2>
              <p className="mt-1 text-xs text-slate-400">Latest workflow activity</p>
            </div>
            <Link to="/history" className="text-sm font-bold text-[#2e8d77] dark:text-mint-300">View all</Link>
          </div>
          {recent.length ? <HistoryTable items={recent} /> : (
            <div className="p-8 text-center text-sm text-slate-500">No applications yet.</div>
          )}
        </Card>

        <div className="space-y-5">
          <Card className="p-5">
            <h2 className="font-bold text-ink-900 dark:text-white">Pending your approval</h2>
            {pendingItems.length ? (
              <div className="mt-4 space-y-2">
                {pendingItems.map((item) => (
                  <Link
                    key={item?.thread_id || item?.id}
                    to={`/apply/${item.thread_id}`}
                    className="block rounded-2xl border border-slate-200 p-3 transition hover:border-mint-400 dark:border-white/10"
                  >
                    <p className="text-sm font-bold text-ink-900 dark:text-white">{item?.company || 'Unknown'}</p>
                    <p className="mt-1 text-xs text-slate-500">{item?.job_title || 'Unknown role'}</p>
                  </Link>
                ))}
              </div>
            ) : (
              <div className="mt-4 rounded-2xl bg-slate-50 p-5 text-center text-sm text-slate-500 dark:bg-white/5">
                <CheckCircle2 className="mx-auto text-mint-500" size={20} />
                <p className="mt-2">All caught up</p>
              </div>
            )}
          </Card>

          <Card className="p-5">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-ink-900 dark:text-white">Backend health</h2>
              <StatusBadge status={healthQuery.data?.status === 'ok' ? 'sent' : 'failed'} />
            </div>
            {healthQuery.data && (
              <dl className="mt-4 space-y-3 text-sm">
                <div className="flex justify-between"><dt className="text-slate-400">Mode</dt><dd className="font-bold">{dryRun ? 'DRY RUN' : 'LIVE'}</dd></div>
                <div className="flex justify-between"><dt className="text-slate-400">Database</dt><dd className="font-bold">{healthQuery.data.components?.database?.connected ? 'Connected' : 'Degraded'}</dd></div>
                <div className="flex justify-between"><dt className="text-slate-400">Checked</dt><dd className="text-slate-500">{formatDate(healthQuery.data.timestamp)}</dd></div>
              </dl>
            )}
          </Card>
        </div>
      </div>
    </section>
  )
}
