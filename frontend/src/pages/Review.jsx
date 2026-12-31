import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ArrowLeft, CheckCircle2, ShieldCheck, TriangleAlert } from 'lucide-react'
import { useApplication } from '../hooks/useApplication'
import { useApprove } from '../hooks/useApprove'
import ExtractedJobInfo from '../components/review/ExtractedJobInfo'
import EmailDraftEditor from '../components/review/EmailDraftEditor'
import EvaluationPanel from '../components/review/EvaluationPanel'
import StatusBadge from '../components/ui/StatusBadge'
import Button from '../components/ui/Button'
import Dialog from '../components/ui/Dialog'
import Card from '../components/ui/Card'
import Skeleton from '../components/ui/Skeleton'
import EmptyState from '../components/ui/EmptyState'
import ProgressSteps from '../components/apply/ProgressSteps'
import { getApiErrorMessage, getSuggestedAction } from '../lib/errors'
import { notifyError, notifySuccess } from '../lib/notifications'
import { toArray } from '../lib/utils'
import { useGmailStatus } from '../hooks/useGmail'

export default function Review() {
  const { threadId } = useParams()
  const application = useApplication(threadId)
  const approval = useApprove()
  const gmailStatus = useGmailStatus()
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const [originalSubject, setOriginalSubject] = useState('')
  const [originalBody, setOriginalBody] = useState('')
  const [sendDialog, setSendDialog] = useState(false)
  const [rejectDialog, setRejectDialog] = useState(false)
  const [feedback, setFeedback] = useState('')

  useEffect(() => {
    const draft = application.data?.draft_email
    if (!draft) return
    const nextSubject = draft.subject ?? ''
    const nextBody = draft.body ?? ''
    setSubject((current) => current || nextSubject)
    setBody((current) => current || nextBody)
    setOriginalSubject(nextSubject)
    setOriginalBody(nextBody)
  }, [application.data])

  const data = application.data
  const status = data?.status ?? ''
  const job = data?.job_info ?? data?.extracted_job
  const draft = data?.draft_email
  const evaluation = data?.evaluation
  const isProcessing = ['processing', 'running', 'started', 'extracting', 'validating', 'matching', 'matching_generating', 'generating', 'correcting', 'evaluating'].includes(status)
  const edited = subject !== originalSubject || body !== originalBody
  const emails = toArray(job?.hr_emails)
  const isDryRun = data?.effective_dry_run !== false
  const liveSendDisabled = data?.live_send_allowed === false
  const gmailConnected = gmailStatus.data?.connected === true
  const canApprove = data?.can_approve && (isDryRun || gmailConnected)

  const resetDraft = () => {
    setSubject(originalSubject)
    setBody(originalBody)
  }

  const performAction = (payload) => {
    approval.mutate(
      { threadId, payload },
      {
        onSuccess: (result) => {
          setSendDialog(false)
          setRejectDialog(false)
          if (result?.status === 'failed') {
            notifyError(result.message || 'Gmail could not send this email.')
          } else {
            notifySuccess(result?.message || 'Action submitted successfully.')
          }
          application.refetch()
        },
        onError: (error) => notifyError(getApiErrorMessage(error)),
      },
    )
  }

  if (application.isLoading) {
    return (
      <div className="space-y-5" aria-busy="true" aria-label="Loading application">
        <Skeleton className="h-16 w-full" />
        <div className="grid gap-5 xl:grid-cols-2">
          <Skeleton className="h-[32rem]" />
          <Skeleton className="h-[32rem]" />
        </div>
      </div>
    )
  }

  if (application.isError) {
    return (
      <EmptyState
        title="Application unavailable"
        description={`${getApiErrorMessage(application.error)} ${getSuggestedAction(application.error)}`}
        action={<Button variant="secondary" onClick={() => application.refetch()}>Try again</Button>}
      />
    )
  }

  if (isProcessing) {
    const stageIndex = ['started', 'extracting', 'validating', 'matching', 'generating', 'correcting', 'evaluating'].indexOf(status)
    return (
      <section className="mx-auto max-w-4xl space-y-5">
        <Link to="/history" className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 dark:text-slate-400">
          <ArrowLeft size={16} />
          Back to history
        </Link>
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-mint-500">Workflow running</p>
              <h1 className="mt-1 text-2xl font-bold">Preparing application</h1>
            </div>
            <StatusBadge status={status} />
          </div>
          <div className="mt-6">
            <ProgressSteps activeIndex={Math.max(stageIndex, 0)} />
          </div>
        </Card>
      </section>
    )
  }

  const resultStatus = ['sent', 'dry_run_sent', 'rejected', 'failed'].includes(status)

  return (
    <section aria-labelledby="review-heading" className="pb-28">
      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <Link to="/history" className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 dark:text-slate-400">
            <ArrowLeft size={16} />
            Back to history
          </Link>
          <h1 id="review-heading" className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl">
            {job?.company || 'Application'} · {job?.job_title || 'Role'}
          </h1>
          {emails.length > 0 && (
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{emails.join(', ')}</p>
          )}
        </div>
        <StatusBadge status={status} />
      </div>

      {toArray(data?.errors).length > 0 && (
        <Card className="mb-5 border-red-200 bg-red-50 p-4 shadow-none dark:border-red-400/20 dark:bg-red-400/10" role="alert">
          {toArray(data.errors).map((error) => (
            <p key={error} className="text-sm font-semibold text-red-700 dark:text-red-300">{error}</p>
          ))}
        </Card>
      )}

      {data?.needs_manual_review && (
        <Card className="mb-5 border-amber-200 bg-amber-50 p-4 shadow-none dark:border-amber-400/20 dark:bg-amber-400/10" role="status">
          <p className="font-bold text-amber-900 dark:text-amber-200">Needs manual review</p>
          <p className="mt-1 text-sm text-amber-800 dark:text-amber-100">
            Verify every claim in this draft against your profile before approving it.
          </p>
        </Card>
      )}

      {data?.can_approve && (
        <Card className={`mb-5 p-4 shadow-none ${isDryRun ? 'border-amber-300 bg-amber-50 dark:border-amber-400/20 dark:bg-amber-400/10' : 'border-red-300 bg-red-50 dark:border-red-400/20 dark:bg-red-400/10'}`} role="status">
          <p className="font-bold">{isDryRun ? 'Dry run' : 'Live send'}</p>
          <p className="mt-1 text-sm">
            {isDryRun
              ? `Approving records a simulation; no email will be sent.${liveSendDisabled ? ' Live sending is disabled by the server.' : ''}`
              : 'Approving sends the reviewed email from your connected Gmail account.'}
          </p>
        </Card>
      )}

      {toArray(data?.warnings).length > 0 && (
        <Card className="mb-5 border-amber-200 bg-amber-50 p-4 shadow-none dark:border-amber-400/20 dark:bg-amber-400/10" role="status">
          {toArray(data.warnings).map((warning) => (
            <p key={warning} className="text-sm font-semibold text-amber-900 dark:text-amber-200">{warning}</p>
          ))}
        </Card>
      )}

      {resultStatus && (
        <Card className="mb-5 flex items-center gap-3 p-4 shadow-none">
          {status === 'failed' ? (
            <TriangleAlert className="text-red-500" size={20} />
          ) : (
            <CheckCircle2 className="text-mint-500" size={20} />
          )}
          <div>
            <p className="font-bold text-ink-900 dark:text-white">
              {status === 'sent' && 'Email sent'}
              {status === 'dry_run_sent' && 'Dry-run email logged'}
              {status === 'rejected' && 'Application rejected'}
              {status === 'failed' && 'Action failed'}
            </p>
            {data?.send_result?.error_message && (
              <p className="mt-1 text-sm text-red-600">{data.send_result.error_message}</p>
            )}
          </div>
        </Card>
      )}

      <div className="grid gap-5 xl:grid-cols-[minmax(280px,0.82fr)_minmax(420px,1.18fr)]">
        <div className="space-y-5">
          <ExtractedJobInfo job={job} />
        </div>
        <div className="space-y-5">
          {draft ? (
            <EmailDraftEditor
              subject={subject}
              body={body}
              onSubjectChange={setSubject}
              onBodyChange={setBody}
              onReset={resetDraft}
            />
          ) : (
            <Card className="grid min-h-72 place-items-center p-6 text-center text-sm text-slate-500">
              Email draft not available.
            </Card>
          )}
          <EvaluationPanel evaluation={evaluation} />
        </div>
      </div>

      <div className="fixed bottom-0 left-0 right-0 z-40 border-t border-slate-200 bg-white/95 px-4 py-3 backdrop-blur-xl dark:border-white/10 dark:bg-ink-950/95 lg:left-64">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="flex items-center gap-2 text-xs font-semibold text-slate-500 dark:text-slate-400">
            <ShieldCheck size={15} className="text-mint-500" />
            {gmailConnected
              ? `Sender: ${gmailStatus.data.email}${isDryRun ? ' (DRY RUN — no email sent)' : ' (LIVE SEND after approval)'}`
              : isDryRun
                ? `Dry run is enabled — no email will be sent.${liveSendDisabled ? ' The server also disables live sending.' : ' Connect Gmail before live mode.'}`
                : 'Connect Gmail before approving a live email.'}
          </p>
          <div className="flex justify-end gap-2">
            <Button
              variant="danger"
              disabled={!data?.can_approve || approval.isPending}
              onClick={() => setRejectDialog(true)}
            >
              Reject
            </Button>
            <Button
              disabled={!canApprove || approval.isPending}
              isLoading={approval.isPending}
              onClick={() => setSendDialog(true)}
            >
              {status === 'failed'
                ? (isDryRun ? 'Retry Dry Run' : 'Retry Send')
                : (isDryRun ? 'Approve Dry Run' : 'Approve & Send')}
            </Button>
          </div>
        </div>
      </div>

      <Dialog
        open={sendDialog}
        title="Confirm approval"
        description="Review the recipient and subject before continuing."
        onClose={() => setSendDialog(false)}
      >
        <dl className="space-y-3 rounded-2xl bg-slate-50 p-4 text-sm dark:bg-white/5">
          <div><dt className="text-xs text-slate-400">Recipient</dt><dd className="mt-1 font-bold">{emails.join(', ') || 'No recipient found'}</dd></div>
          <div><dt className="text-xs text-slate-400">Subject</dt><dd className="mt-1 font-bold">{subject || 'No subject'}</dd></div>
          <div><dt className="text-xs text-slate-400">Sender</dt><dd className="mt-1 font-bold">{gmailStatus.data?.email || 'Connect Gmail to choose a sender'}</dd></div>
          <div><dt className="text-xs text-slate-400">Delivery mode</dt><dd className="mt-1 font-bold">{isDryRun ? `DRY RUN — no email will be sent${liveSendDisabled ? '; server live sending is disabled' : ''}` : 'LIVE SEND — email will be sent after approval'}</dd></div>
        </dl>
        <div className="mt-5 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setSendDialog(false)}>Cancel</Button>
          <Button
            isLoading={approval.isPending}
            onClick={() => performAction({
              action: edited ? 'edit' : 'approve',
              ...(edited ? { edited_subject: subject, edited_body: body } : {}),
            })}
          >
            Confirm
          </Button>
        </div>
      </Dialog>

      <Dialog
        open={rejectDialog}
        title="Reject application"
        description="Optionally explain why this application should be rejected."
        onClose={() => setRejectDialog(false)}
      >
        <label htmlFor="reject-feedback" className="text-sm font-bold">Feedback</label>
        <textarea
          id="reject-feedback"
          rows={4}
          value={feedback}
          onChange={(event) => setFeedback(event.target.value)}
          className="mt-2 w-full rounded-xl border border-slate-200 p-3 text-sm dark:border-white/10 dark:bg-white/5"
          placeholder="Not a good match, wrong role..."
        />
        <div className="mt-5 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setRejectDialog(false)}>Cancel</Button>
          <Button
            variant="danger"
            isLoading={approval.isPending}
            onClick={() => performAction({ action: 'reject', feedback })}
          >
            Reject application
          </Button>
        </div>
      </Dialog>
    </section>
  )
}
