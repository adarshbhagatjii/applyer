import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowRight, LoaderCircle } from 'lucide-react'
import { useProfile } from '../hooks/useProfile'
import { useApplyText } from '../hooks/useApplyText'
import { useApplyImage } from '../hooks/useApplyImage'
import TextApplicationForm from '../components/apply/TextApplicationForm'
import ImageApplicationForm from '../components/apply/ImageApplicationForm'
import Card from '../components/ui/Card'
import Skeleton from '../components/ui/Skeleton'
import { getApiErrorMessage, getSuggestedAction } from '../lib/errors'
import { notifyError, notifySuccess } from '../lib/notifications'

export default function NewApplication() {
  const navigate = useNavigate()
  const profileQuery = useProfile()
  const textMutation = useApplyText()
  const imageMutation = useApplyImage()
  const [tab, setTab] = useState('text')

  const isSubmitting = textMutation.isPending || imageMutation.isPending
  const error = textMutation.error || imageMutation.error

  const succeed = (data) => {
    notifySuccess(data?.message || 'Application workflow started.')
    if (data?.thread_id) navigate(`/apply/${data.thread_id}`)
  }

  const fail = (reason) => {
    notifyError(getApiErrorMessage(reason))
  }

  if (profileQuery.isLoading) {
    return (
      <div className="space-y-5" aria-busy="true">
        <Skeleton className="h-16 w-64" />
        <Skeleton className="h-96 w-full" />
      </div>
    )
  }

  if (profileQuery.isError) {
    return (
      <Card className="mx-auto max-w-2xl p-8 text-center">
        <span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-coral/10 text-[#b45d4e]">
          <AlertCircle size={22} />
        </span>
        <h1 className="mt-4 text-2xl font-bold text-ink-900 dark:text-white">
          Add your profile first
        </h1>
        <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500 dark:text-slate-400">
          Email drafts are generated only from your parsed resume. Upload it once, then start applying.
        </p>
        <Link
          to="/profile"
          className="mt-5 inline-flex h-11 items-center gap-2 rounded-xl bg-mint-300 px-4 text-sm font-bold text-ink-950"
        >
          Go to Profile
          <ArrowRight size={16} />
        </Link>
      </Card>
    )
  }

  return (
    <section aria-labelledby="new-application-heading" className="mx-auto max-w-5xl space-y-5">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-mint-500">Create</p>
        <h1 id="new-application-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
          New Application
        </h1>
      </div>

      {error && (
        <Card className="border-red-200 bg-red-50 p-4 shadow-none dark:border-red-400/20 dark:bg-red-400/10" role="alert">
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 shrink-0 text-red-600" size={18} />
            <div>
              <p className="text-sm font-bold text-red-800 dark:text-red-200">{getApiErrorMessage(error)}</p>
              <p className="mt-1 text-sm text-red-700/80 dark:text-red-200/80">{getSuggestedAction(error)}</p>
            </div>
          </div>
        </Card>
      )}

      {isSubmitting && (
        <Card className="flex items-center justify-between gap-4 p-5" aria-busy="true">
          <div>
            <p className="font-bold text-ink-900 dark:text-white">
              {imageMutation.isPending ? 'Uploading and analyzing screenshot' : 'Preparing your application'}
            </p>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Waiting for the backend to finish processing. This may take a moment.
            </p>
          </div>
          <LoaderCircle className="shrink-0 animate-spin text-mint-500" aria-hidden="true" />
        </Card>
      )}

      <div className="inline-flex rounded-2xl border border-slate-200 bg-white p-1 dark:border-white/10 dark:bg-ink-900" role="tablist" aria-label="Application input method">
        {[
          ['text', 'Paste Text'],
          ['image', 'Upload Screenshot'],
        ].map(([value, label]) => (
          <button
            key={value}
            type="button"
            role="tab"
            aria-selected={tab === value}
            onClick={() => setTab(value)}
            className={`rounded-xl px-4 py-2 text-sm font-bold transition ${
              tab === value
                ? 'bg-mint-300 text-ink-950'
                : 'text-slate-500 hover:text-ink-900 dark:text-slate-400 dark:hover:text-white'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'text' ? (
        <TextApplicationForm
          isSubmitting={textMutation.isPending}
          onSubmit={({ text, shareToExplore }) =>
            textMutation.mutate(
              { text, shareToExplore },
              { onSuccess: succeed, onError: fail },
            )
          }
        />
      ) : (
        <ImageApplicationForm
          isSubmitting={imageMutation.isPending}
          onSubmit={({ file, shareToExplore }) =>
            imageMutation.mutate(
              { file, shareToExplore },
              { onSuccess: succeed, onError: fail },
            )
          }
        />
      )}
    </section>
  )
}
