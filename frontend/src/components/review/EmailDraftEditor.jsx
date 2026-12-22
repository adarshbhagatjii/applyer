import PropTypes from 'prop-types'
import { RotateCcw } from 'lucide-react'
import Card from '../ui/Card'
import Button from '../ui/Button'
import { wordCount } from '../../lib/utils'

export default function EmailDraftEditor({
  subject,
  body,
  onSubjectChange,
  onBodyChange,
  onReset,
}) {
  return (
    <Card className="p-5 sm:p-6">
      <div className="flex items-center justify-between gap-3">
        <h2 className="font-bold text-ink-900 dark:text-white">Email Draft</h2>
        <Button type="button" variant="ghost" size="sm" onClick={onReset}>
          <RotateCcw size={14} />
          Reset to original
        </Button>
      </div>

      <label htmlFor="email-subject" className="mt-5 block text-sm font-bold text-ink-900 dark:text-white">
        Subject
      </label>
      <input
        id="email-subject"
        value={subject}
        onChange={(event) => onSubjectChange(event.target.value)}
        className="mt-2 h-11 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 text-sm dark:border-white/10 dark:bg-white/[0.03] dark:text-white"
      />

      <div className="mt-4 flex items-center justify-between">
        <label htmlFor="email-body" className="text-sm font-bold text-ink-900 dark:text-white">
          Message
        </label>
        <span className="text-xs text-slate-400" aria-live="polite">
          {wordCount(body)} words
        </span>
      </div>
      <textarea
        id="email-body"
        rows={16}
        value={body}
        onChange={(event) => onBodyChange(event.target.value)}
        className="mt-2 w-full resize-y rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 dark:border-white/10 dark:bg-white/[0.03] dark:text-white"
      />
    </Card>
  )
}

EmailDraftEditor.propTypes = {
  subject: PropTypes.string.isRequired,
  body: PropTypes.string.isRequired,
  onSubjectChange: PropTypes.func.isRequired,
  onBodyChange: PropTypes.func.isRequired,
  onReset: PropTypes.func.isRequired,
}
