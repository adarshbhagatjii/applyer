import { useState } from 'react'
import PropTypes from 'prop-types'
import { ChevronDown, TriangleAlert } from 'lucide-react'
import Card from '../ui/Card'
import Badge from '../ui/Badge'
import ScoreBar from '../ui/ScoreBar'
import { toArray } from '../../lib/utils'

const dimensions = [
  ['relevance', 'Relevance'],
  ['personalization', 'Personalization'],
  ['accuracy', 'Accuracy'],
  ['tone', 'Tone'],
  ['clarity', 'Clarity'],
  ['instruction_compliance', 'Instruction compliance'],
]

export default function EvaluationPanel({ evaluation }) {
  const [openDimension, setOpenDimension] = useState('')
  const overall = Number(evaluation?.overall_score ?? 0)
  const safeOverall = Number.isFinite(overall) ? overall : 0
  const circumference = 289
  const dashOffset = circumference - (safeOverall / 10) * circumference
  const warnings = toArray(evaluation?.critical_issues)
  const accuracyWarnings = toArray(evaluation?.accuracy?.suggestions)

  return (
    <Card className="p-5 sm:p-6">
      {warnings.length > 0 || accuracyWarnings.length > 0 ? (
        <div className="mb-5 rounded-2xl border border-red-200 bg-red-50 p-4 dark:border-red-400/20 dark:bg-red-400/10" role="alert">
          <div className="flex items-start gap-2 text-red-700 dark:text-red-300">
            <TriangleAlert size={18} className="mt-0.5 shrink-0" />
            <div>
              <p className="text-sm font-bold">Accuracy warning</p>
              <ul className="mt-1 list-disc pl-5 text-xs leading-5">
                {[...warnings, ...accuracyWarnings].slice(0, 5).map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      ) : null}

      <div className="grid items-center gap-5 sm:grid-cols-[150px_1fr]">
        <div className="relative mx-auto h-36 w-36">
          <svg viewBox="0 0 110 110" className="-rotate-90" aria-label={`Overall score ${safeOverall} out of 10`}>
            <circle cx="55" cy="55" r="46" fill="none" stroke="currentColor" className="text-slate-200 dark:text-white/10" strokeWidth="8" />
            <circle
              cx="55"
              cy="55"
              r="46"
              fill="none"
              stroke="currentColor"
              className={safeOverall < 6 ? 'text-red-500' : safeOverall < 8 ? 'text-amber-400' : 'text-mint-400'}
              strokeWidth="8"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={dashOffset}
            />
          </svg>
          <div className="absolute inset-0 grid place-items-center text-center">
            <div>
              <p className="text-3xl font-bold text-ink-900 dark:text-white">{safeOverall.toFixed(1)}</p>
              <p className="text-xs text-slate-400">out of 10</p>
            </div>
          </div>
        </div>
        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-slate-400">Verdict</p>
          <Badge
            tone={safeOverall >= 8 ? 'success' : safeOverall >= 6 ? 'warning' : 'danger'}
            className="mt-2"
          >
            {evaluation?.verdict?.replaceAll('_', ' ') || 'Unknown'}
          </Badge>
        </div>
      </div>

      <div className="mt-6 space-y-4">
        {dimensions.map(([key, label]) => {
          const dimension = evaluation?.[key]
          const open = openDimension === key
          return (
            <div key={key} className="rounded-2xl border border-slate-200 p-3 dark:border-white/10">
              <button
                type="button"
                onClick={() => setOpenDimension(open ? '' : key)}
                className="w-full"
                aria-expanded={open}
              >
                <div className="pointer-events-none">
                  <ScoreBar
                    label={label}
                    score={dimension?.score}
                    feedback={open ? dimension?.reasoning : ''}
                  />
                </div>
              </button>
              {open && (
                <div className="mt-2 border-t border-slate-100 pt-3 text-xs leading-5 text-slate-500 dark:border-white/10 dark:text-slate-400">
                  {toArray(dimension?.suggestions).length > 0 ? (
                    <ul className="list-disc pl-5">
                      {toArray(dimension.suggestions).map((suggestion) => (
                        <li key={suggestion}>{suggestion}</li>
                      ))}
                    </ul>
                  ) : (
                    <p>No specific suggestions.</p>
                  )}
                </div>
              )}
              <ChevronDown size={14} className="ml-auto mt-1 text-slate-400" aria-hidden="true" />
            </div>
          )
        })}
      </div>
    </Card>
  )
}

EvaluationPanel.propTypes = {
  evaluation: PropTypes.object,
}
