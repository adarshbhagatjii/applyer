import { useState } from 'react'
import PropTypes from 'prop-types'
import { Clipboard, Sparkles } from 'lucide-react'
import { z } from 'zod'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import Button from '../ui/Button'
import Card from '../ui/Card'
import { notifyError } from '../../lib/notifications'

const schema = z.object({
  text: z.string().trim().min(20, 'Paste at least 20 characters from the job posting.'),
  shareToExplore: z.boolean().default(true),
})

export default function TextApplicationForm({ onSubmit, isSubmitting }) {
  const [showExample, setShowExample] = useState(false)
  const { register, handleSubmit, setValue, watch, formState: { errors } } = useForm({
    resolver: zodResolver(schema),
    defaultValues: { text: '', shareToExplore: true },
  })
  const text = watch('text')

  const pasteFromClipboard = async () => {
    try {
      const value = await navigator.clipboard.readText()
      setValue('text', value, { shouldValidate: true })
    } catch {
      notifyError('Clipboard access was blocked. Paste with Ctrl/Cmd + V instead.')
    }
  }

  return (
    <Card className="p-5 sm:p-6">
      <form onSubmit={handleSubmit(onSubmit)} noValidate>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-bold text-ink-900 dark:text-white">Paste a job posting</h2>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Include the role, requirements, and recruiter instructions.
            </p>
          </div>
          <div className="flex gap-2">
            <Button type="button" variant="secondary" size="sm" onClick={() => setShowExample((value) => !value)}>
              <Sparkles size={15} />
              Example
            </Button>
            <Button type="button" variant="secondary" size="sm" onClick={pasteFromClipboard}>
              <Clipboard size={15} />
              Paste
            </Button>
          </div>
        </div>

        {showExample && (
          <div className="mt-4 rounded-2xl border border-mint-400/30 bg-mint-300/10 p-4 text-sm leading-6 text-slate-600 dark:text-slate-300" aria-live="polite">
            Senior Frontend Engineer at Acme Inc. Build accessible React interfaces for a B2B platform.
            Required: React, JavaScript, CSS, 4+ years experience. Email applications to careers@acme.com.
            Include the requisition code FE-204 in the subject.
          </div>
        )}

        <label htmlFor="job-text" className="mt-5 block text-sm font-bold text-ink-900 dark:text-white">
          Job posting
        </label>
        <textarea
          id="job-text"
          rows={12}
          {...register('text')}
          placeholder="Paste the full job description..."
          className="mt-2 w-full resize-y rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 dark:border-white/10 dark:bg-white/[0.03] dark:text-white"
        />
        <div className="mt-2 flex items-center justify-between gap-3">
          {errors.text ? (
            <p className="text-sm font-semibold text-red-600" role="alert">{errors.text.message}</p>
          ) : (
            <span aria-live="polite" className="text-xs text-slate-400">Minimum 20 characters</span>
          )}
          <span className="text-xs text-slate-400">{text?.length ?? 0} characters</span>
        </div>

        <label className="mt-4 flex items-start gap-3 text-sm text-slate-600 dark:text-slate-300">
          <input
            type="checkbox"
            {...register('shareToExplore')}
            className="mt-0.5 h-4 w-4 accent-ink-900"
          />
          <span>
            <span className="font-semibold text-ink-900 dark:text-white">
              Share this job in Explore
            </span>
            <span className="mt-1 block text-xs text-slate-500 dark:text-slate-400">
              Only cleaned job details are shared. Your profile, notes, screenshot, and application stay private.
            </span>
          </span>
        </label>

        <div className="mt-5 flex justify-end">
          <Button type="submit" isLoading={isSubmitting}>Analyze application</Button>
        </div>
      </form>
    </Card>
  )
}

TextApplicationForm.propTypes = {
  onSubmit: PropTypes.func.isRequired,
  isSubmitting: PropTypes.bool,
}
