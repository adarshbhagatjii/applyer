import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { applyToExploreJob, getExploreJob, reportExploreJob } from '../api/explore'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import Skeleton from '../components/ui/Skeleton'

export default function ExploreDetail() {
  const { jobId } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [externalLink, setExternalLink] = useState('')
  const jobQuery = useQuery({
    queryKey: ['explore-job', jobId],
    queryFn: () => getExploreJob(jobId),
  })
  const applyMutation = useMutation({
    mutationFn: () => applyToExploreJob(jobId),
    onSuccess: (result) => {
      if (result.thread_id) {
        navigate(`/apply/${result.thread_id}`)
        return
      }
      if (result.apply_link) {
        setExternalLink(result.apply_link)
        queryClient.setQueryData(['explore-job', jobId], (current) =>
          current ? { ...current, applied: result.applied } : current,
        )
      }
      queryClient.invalidateQueries({ queryKey: ['explore'] })
    },
  })
  const reportMutation = useMutation({
    mutationFn: () => reportExploreJob(jobId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['explore'] })
      queryClient.invalidateQueries({ queryKey: ['explore-job', jobId] })
    },
  })

  if (jobQuery.isLoading) {
    return <Skeleton className="mx-auto h-96 max-w-3xl rounded-2xl" aria-label="Loading job details" />
  }
  if (jobQuery.isError) {
    return (
      <Card className="mx-auto max-w-3xl p-8 text-center" role="alert">
        <h1 className="text-xl font-bold">Job details are unavailable</h1>
        <Link to="/explore" className="mt-4 inline-block text-sm font-bold underline">Back to Explore</Link>
      </Card>
    )
  }

  const job = jobQuery.data
  const employerLink = externalLink || (!job.recipient_email ? job.apply_link : '')
  return (
    <section className="mx-auto max-w-3xl space-y-5">
      <Link to="/explore" className="text-sm font-bold text-mint-600 hover:underline">← Back to Explore</Link>
      <Card className="p-6 sm:p-8">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-mint-500">Shared job</p>
        <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-ink-900 dark:text-white">{job.title}</h1>
            <p className="mt-1 text-lg text-slate-600 dark:text-slate-300">{job.company}</p>
          </div>
          {job.applied && (
            <span className="rounded-full bg-mint-300/30 px-3 py-1 text-sm font-bold">Applied</span>
          )}
        </div>
        <p className="mt-3 text-sm text-slate-500">
          {[job.location, job.work_mode, job.employment_type].filter(Boolean).join(' · ')}
        </p>
        {job.salary && <p className="mt-2 text-sm font-semibold">Salary: {job.salary}</p>}
        {job.experience && <p className="mt-1 text-sm">Experience: {job.experience}</p>}

        <h2 className="mt-7 font-bold">Job description</h2>
        <p className="mt-2 whitespace-pre-line text-sm leading-7 text-slate-600 dark:text-slate-300">
          {job.description || 'No description provided.'}
        </p>

        {job.skills?.length > 0 && (
          <>
            <h2 className="mt-6 font-bold">Skills</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{job.skills.join(', ')}</p>
          </>
        )}
        {job.requirements?.length > 0 && (
          <>
            <h2 className="mt-6 font-bold">Requirements</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-600 dark:text-slate-300">
              {job.requirements.map((requirement) => <li key={requirement}>{requirement}</li>)}
            </ul>
          </>
        )}
        {job.responsibilities?.length > 0 && (
          <>
            <h2 className="mt-6 font-bold">Responsibilities</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-600 dark:text-slate-300">
              {job.responsibilities.map((responsibility) => <li key={responsibility}>{responsibility}</li>)}
            </ul>
          </>
        )}

        <p className="mt-7 rounded-xl bg-amber-100/70 p-3 text-sm text-amber-900 dark:bg-amber-300/10 dark:text-amber-100">
          This post comes from another user. Verify the employer, job details, and application destination before proceeding.
        </p>
        {applyMutation.isError && (
          <p className="mt-3 text-sm text-red-600" role="alert">Couldn’t start the application. Please try again.</p>
        )}
        {reportMutation.isError && (
          <p className="mt-3 text-sm text-red-600" role="alert">Couldn’t report this job. You may already have reported it.</p>
        )}
        {employerLink && (
          <a
            href={employerLink}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-4 inline-flex text-sm font-bold text-mint-700 underline"
          >
            Open employer application link
          </a>
        )}
        <div className="mt-5 flex flex-wrap gap-3">
          {!job.applied && (
            <Button isLoading={applyMutation.isPending} onClick={() => applyMutation.mutate()}>
              Apply
            </Button>
          )}
          <Button
            variant="secondary"
            isLoading={reportMutation.isPending}
            onClick={() => reportMutation.mutate()}
          >
            Report job
          </Button>
        </div>
      </Card>
    </section>
  )
}
