import PropTypes from 'prop-types'
import { ChevronDown, Mail } from 'lucide-react'
import Card from '../ui/Card'
import { toArray } from '../../lib/utils'

export default function ExtractedJobInfo({ job }) {
  const emails = toArray(job?.hr_emails)
  const requiredSkills = toArray(job?.required_skills)
  const missingFields = toArray(job?.missing_fields)

  const items = [
    ['Company', job?.company],
    ['Job title', job?.job_title],
    ['Location', job?.location],
    ['Experience', job?.experience_required],
    ['Education', job?.education_required],
    ['Deadline', job?.application_deadline],
  ]

  return (
    <Card className="p-5 sm:p-6">
      <div className="flex items-center justify-between gap-3">
        <h2 className="font-bold text-ink-900 dark:text-white">Extracted Job Info</h2>
        {job?.confidence_score != null && (
          <span className="text-xs font-bold text-slate-400">
            {Math.round(Number(job.confidence_score) * 100)}% confidence
          </span>
        )}
      </div>

      <dl className="mt-5 grid gap-4 sm:grid-cols-2">
        {items.map(([label, value]) => (
          <div key={label}>
            <dt className="text-xs font-bold uppercase tracking-wide text-slate-400">{label}</dt>
            <dd className="mt-1 text-sm font-semibold text-ink-900 dark:text-slate-100">
              {value || <span className="font-normal text-slate-400">Not found</span>}
            </dd>
          </div>
        ))}
      </dl>

      <div className="mt-5">
        <p className="text-xs font-bold uppercase tracking-wide text-slate-400">HR emails</p>
        {emails.length ? (
          <div className="mt-2 flex flex-wrap gap-2">
            {emails.map((email) => (
              <a
                key={email}
                href={`mailto:${email}`}
                className="inline-flex items-center gap-1.5 rounded-full border border-mint-400/30 bg-mint-300/10 px-3 py-1.5 text-sm font-semibold text-[#267a67] dark:text-mint-300"
              >
                <Mail size={13} />
                {email}
              </a>
            ))}
          </div>
        ) : (
          <p className="mt-2 text-sm font-semibold text-red-600">No HR email found</p>
        )}
      </div>

      {requiredSkills.length > 0 && (
        <div className="mt-5">
          <p className="text-xs font-bold uppercase tracking-wide text-slate-400">Required skills</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {requiredSkills.map((skill) => (
              <span key={skill} className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-600 dark:bg-white/10 dark:text-slate-300">
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {job?.application_instructions && (
        <div className="mt-5 rounded-2xl border border-amber-300/50 bg-amber-50 p-4 dark:border-amber-400/20 dark:bg-amber-400/10">
          <p className="text-xs font-bold uppercase tracking-wide text-amber-700 dark:text-amber-300">
            Application instructions
          </p>
          <p className="mt-2 text-sm font-semibold leading-6 text-amber-900 dark:text-amber-100">
            {job.application_instructions}
          </p>
        </div>
      )}

      {missingFields.length > 0 && (
        <p className="mt-4 text-xs text-slate-500 dark:text-slate-400">
          Missing fields: {missingFields.join(', ')}
        </p>
      )}

      {job?.job_description && (
        <details className="mt-5 rounded-2xl border border-slate-200 p-4 dark:border-white/10">
          <summary className="cursor-pointer list-none text-sm font-bold text-ink-900 dark:text-white">
            <span className="inline-flex items-center gap-2">
              Job description
              <ChevronDown size={15} />
            </span>
          </summary>
          <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-600 dark:text-slate-300">
            {job.job_description}
          </p>
        </details>
      )}
    </Card>
  )
}

ExtractedJobInfo.propTypes = {
  job: PropTypes.object,
}
