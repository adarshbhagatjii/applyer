import PropTypes from 'prop-types'
import { Check, LoaderCircle } from 'lucide-react'

const steps = ['Extracting', 'Validating', 'Matching', 'Generating', 'Correcting', 'Evaluating']

export default function ProgressSteps({ activeIndex }) {
  return (
    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3" aria-live="polite" aria-label="Application progress">
      {steps.map((step, index) => {
        const complete = index < activeIndex
        const active = index === activeIndex
        return (
          <div
            key={step}
            className={`flex items-center gap-3 rounded-2xl border px-3 py-3 ${
              active
                ? 'border-mint-400 bg-mint-300/15'
                : complete
                  ? 'border-mint-400/20 bg-mint-300/5'
                  : 'border-slate-200 bg-slate-50 dark:border-white/10 dark:bg-white/[0.03]'
            }`}
          >
            <span
              className={`grid h-8 w-8 shrink-0 place-items-center rounded-full ${
                active
                  ? 'bg-mint-300 text-ink-950'
                  : complete
                    ? 'bg-mint-400 text-ink-950'
                    : 'bg-slate-200 text-slate-500 dark:bg-white/10 dark:text-slate-400'
              }`}
            >
              {complete ? <Check size={15} /> : active ? <LoaderCircle size={15} className="animate-spin" /> : index + 1}
            </span>
            <span className={`text-sm font-bold ${active ? 'text-ink-900 dark:text-white' : 'text-slate-500 dark:text-slate-400'}`}>
              {step}
            </span>
          </div>
        )
      })}
    </div>
  )
}

ProgressSteps.propTypes = {
  activeIndex: PropTypes.number.isRequired,
}
