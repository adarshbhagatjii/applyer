import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import Card from '../components/ui/Card'
import Button from '../components/ui/Button'
import Skeleton from '../components/ui/Skeleton'
import { getExploreJobs } from '../api/explore'

const PAGE_SIZE = 12

export default function Explore() {
  const [filters, setFilters] = useState({
    search: '',
    location: '',
    work_mode: '',
    skill: '',
  })
  const [submittedFilters, setSubmittedFilters] = useState(filters)
  const [offset, setOffset] = useState(0)
  const query = useQuery({
    queryKey: ['explore', submittedFilters, offset],
    queryFn: () =>
      getExploreJobs({
        ...Object.fromEntries(
          Object.entries(submittedFilters).filter(([, value]) => value.trim()),
        ),
        limit: PAGE_SIZE,
        offset,
      }),
  })

  const submitFilters = (event) => {
    event.preventDefault()
    setOffset(0)
    setSubmittedFilters(filters)
  }

  return (
    <section className="mx-auto max-w-6xl space-y-6" aria-labelledby="explore-heading">
      <header>
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-mint-500">Community job board</p>
        <h1 id="explore-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
          Explore jobs
        </h1>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
          Posts are shared by other users. Verify every job and employer before applying.
        </p>
      </header>

      <Card className="p-4 sm:p-5">
        <form onSubmit={submitFilters} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <label className="sm:col-span-2 lg:col-span-2">
            <span className="sr-only">Search jobs</span>
            <span className="relative block">
              <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                aria-label="Search jobs"
                value={filters.search}
                onChange={(event) => setFilters({ ...filters, search: event.target.value })}
                placeholder="Search title, company, description"
                className="h-11 w-full rounded-xl border border-slate-200 bg-white pl-9 pr-3 text-sm dark:border-white/10 dark:bg-white/5 dark:text-white"
              />
            </span>
          </label>
          <input
            aria-label="Filter by location"
            value={filters.location}
            onChange={(event) => setFilters({ ...filters, location: event.target.value })}
            placeholder="Location"
            className="h-11 rounded-xl border border-slate-200 bg-white px-3 text-sm dark:border-white/10 dark:bg-white/5 dark:text-white"
          />
          <select
            aria-label="Filter by work mode"
            value={filters.work_mode}
            onChange={(event) => setFilters({ ...filters, work_mode: event.target.value })}
            className="h-11 rounded-xl border border-slate-200 bg-white px-3 text-sm dark:border-white/10 dark:bg-white/5 dark:text-white"
          >
            <option value="">Any work mode</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="on-site">On-site</option>
          </select>
          <div className="flex gap-2">
            <input
              aria-label="Filter by skill"
              value={filters.skill}
              onChange={(event) => setFilters({ ...filters, skill: event.target.value })}
              placeholder="Skill"
              className="h-11 min-w-0 flex-1 rounded-xl border border-slate-200 bg-white px-3 text-sm dark:border-white/10 dark:bg-white/5 dark:text-white"
            />
            <Button type="submit">Search</Button>
          </div>
        </form>
      </Card>

      {query.isLoading && (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3" aria-label="Loading jobs">
          {Array.from({ length: 6 }, (_, index) => (
            <Skeleton key={index} className="h-52 rounded-2xl" />
          ))}
        </div>
      )}
      {query.isError && (
        <Card className="p-8 text-center" role="alert">
          <h2 className="font-bold">Jobs couldn’t be loaded</h2>
          <p className="mt-2 text-sm text-slate-500">Check your connection and try again.</p>
          <Button className="mt-4" onClick={() => query.refetch()}>Try again</Button>
        </Card>
      )}
      {query.isSuccess && query.data.jobs.length === 0 && (
        <Card className="p-10 text-center">
          <h2 className="font-bold">No jobs found</h2>
          <p className="mt-2 text-sm text-slate-500">Try changing your search or filters.</p>
        </Card>
      )}

      {query.isSuccess && query.data.jobs.length > 0 && (
        <>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {query.data.jobs.map((job) => (
              <Card key={job.id} className="flex flex-col p-5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="font-bold text-ink-900 dark:text-white">{job.title}</h2>
                    <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{job.company}</p>
                  </div>
                  {job.applied && (
                    <span className="rounded-full bg-mint-300/30 px-2.5 py-1 text-xs font-bold text-ink-900 dark:text-mint-200">
                      Applied
                    </span>
                  )}
                </div>
                <p className="mt-3 line-clamp-3 flex-1 text-sm leading-6 text-slate-600 dark:text-slate-300">
                  {job.description || 'No description provided.'}
                </p>
                <div className="mt-4 flex flex-wrap gap-2 text-xs text-slate-500">
                  {job.location && <span>{job.location}</span>}
                  {job.work_mode && <span>{job.work_mode}</span>}
                  {job.employment_type && <span>{job.employment_type}</span>}
                </div>
                {job.skills?.length > 0 && (
                  <p className="mt-3 line-clamp-1 text-xs text-slate-500">
                    Skills: {job.skills.join(', ')}
                  </p>
                )}
                <Link
                  to={`/explore/${job.id}`}
                  className="mt-4 inline-flex h-10 items-center justify-center rounded-xl border border-slate-200 text-sm font-bold text-ink-900 hover:border-mint-400 dark:border-white/10 dark:text-white"
                >
                  View job
                </Link>
              </Card>
            ))}
          </div>
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-500">
              {query.data.total ? `${offset + 1}-${Math.min(offset + PAGE_SIZE, query.data.total)} of ${query.data.total}` : '0 jobs'}
            </p>
            <div className="flex gap-2">
              <Button
                variant="secondary"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              >
                Previous
              </Button>
              <Button
                variant="secondary"
                disabled={offset + PAGE_SIZE >= query.data.total}
                onClick={() => setOffset(offset + PAGE_SIZE)}
              >
                Next
              </Button>
            </div>
          </div>
        </>
      )}
    </section>
  )
}
