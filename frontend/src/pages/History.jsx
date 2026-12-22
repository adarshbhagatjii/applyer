import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import { useApplications } from '../hooks/useApplications'
import Card from '../components/ui/Card'
import Button from '../components/ui/Button'
import Skeleton from '../components/ui/Skeleton'
import EmptyState from '../components/ui/EmptyState'
import HistoryTable from '../components/history/HistoryTable'
import { getApiErrorMessage } from '../lib/errors'

const PAGE_SIZE = 10

export default function History() {
  const applicationsQuery = useApplications({ limit: 100, offset: 0 })
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [sort, setSort] = useState('date')
  const [page, setPage] = useState(1)

  const items = useMemo(() => {
    const source = Array.isArray(applicationsQuery.data) ? applicationsQuery.data : []
    const needle = search.trim().toLowerCase()
    const filtered = source.filter((item) => {
      const matchesSearch =
        !needle ||
        [item?.company, item?.job_title, item?.hr_email].some((value) =>
          String(value ?? '').toLowerCase().includes(needle),
        )
      const matchesStatus = !status || item?.status === status
      return matchesSearch && matchesStatus
    })
    return [...filtered].sort((a, b) => {
      if (sort === 'score') {
        return Number(b?.overall_score ?? -1) - Number(a?.overall_score ?? -1)
      }
      return new Date(b?.created_at ?? 0) - new Date(a?.created_at ?? 0)
    })
  }, [applicationsQuery.data, search, status, sort])

  const pageCount = Math.max(1, Math.ceil(items.length / PAGE_SIZE))
  const safePage = Math.min(page, pageCount)
  const pagedItems = items.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE)

  if (applicationsQuery.isLoading) {
    return (
      <div className="space-y-5" aria-busy="true">
        <Skeleton className="h-16 w-64" />
        <Skeleton className="h-20 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    )
  }

  if (applicationsQuery.isError) {
    return (
      <EmptyState
        title="History unavailable"
        description={getApiErrorMessage(applicationsQuery.error)}
        action={<Button variant="secondary" onClick={() => applicationsQuery.refetch()}>Try again</Button>}
      />
    )
  }

  if (!items.length && !search && !status) {
    return (
      <section aria-labelledby="history-heading">
        <h1 id="history-heading" className="mb-5 text-2xl font-bold tracking-tight">Application History</h1>
        <EmptyState
          title="No applications yet"
          description="Start a new application and its workflow history will appear here."
          action={<Link to="/apply/new" className="inline-flex h-11 items-center rounded-xl bg-mint-300 px-4 text-sm font-bold text-ink-950">New Application</Link>}
        />
      </section>
    )
  }

  return (
    <section aria-labelledby="history-heading" className="space-y-5">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-mint-500">Records</p>
        <h1 id="history-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Application History</h1>
      </div>

      <Card className="p-4">
        <div className="grid gap-3 md:grid-cols-[minmax(220px,1fr)_180px_180px]">
          <label className="relative">
            <span className="sr-only">Search applications</span>
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={16} />
            <input
              value={search}
              onChange={(event) => {
                setSearch(event.target.value)
                setPage(1)
              }}
              placeholder="Search company, role, or email"
              className="h-11 w-full rounded-xl border border-slate-200 bg-white pl-9 pr-3 text-sm dark:border-white/10 dark:bg-white/5"
            />
          </label>
          <label>
            <span className="sr-only">Filter by status</span>
            <select
              value={status}
              onChange={(event) => {
                setStatus(event.target.value)
                setPage(1)
              }}
              className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm dark:border-white/10 dark:bg-white/5"
            >
              <option value="">All statuses</option>
              <option value="awaiting_approval">Awaiting approval</option>
              <option value="processing">Processing</option>
              <option value="sent">Sent</option>
              <option value="dry_run_sent">Dry-run sent</option>
              <option value="rejected">Rejected</option>
              <option value="failed">Failed</option>
            </select>
          </label>
          <label>
            <span className="sr-only">Sort applications</span>
            <select
              value={sort}
              onChange={(event) => setSort(event.target.value)}
              className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm dark:border-white/10 dark:bg-white/5"
            >
              <option value="date">Sort by date</option>
              <option value="score">Sort by score</option>
            </select>
          </label>
        </div>
      </Card>

      <Card className="overflow-hidden">
        {pagedItems.length ? (
          <HistoryTable items={pagedItems} />
        ) : (
          <div className="p-10 text-center text-sm text-slate-500">No applications match these filters.</div>
        )}
      </Card>

      {pageCount > 1 && (
        <div className="flex items-center justify-between">
          <p className="text-xs text-slate-400">
            Page {safePage} of {pageCount}
          </p>
          <div className="flex gap-2">
            <Button variant="secondary" size="sm" disabled={safePage === 1} onClick={() => setPage((value) => value - 1)}>Previous</Button>
            <Button variant="secondary" size="sm" disabled={safePage === pageCount} onClick={() => setPage((value) => value + 1)}>Next</Button>
          </div>
        </div>
      )}
    </section>
  )
}
