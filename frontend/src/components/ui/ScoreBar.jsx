import PropTypes from 'prop-types'

export default function ScoreBar({ label, score, max = 10, feedback }) {
  const numericScore = Number(score)
  const safeScore = Number.isFinite(numericScore)
    ? Math.min(Math.max(numericScore, 0), max)
    : 0
  const percent = (safeScore / max) * 100
  const color =
    percent < 40 ? 'bg-red-500' : percent < 70 ? 'bg-amber-400' : 'bg-mint-400'

  return (
    <div>
      <div className="mb-2 flex items-end justify-between gap-3">
        <span className="text-sm font-bold text-ink-900 dark:text-white">{label}</span>
        <span className="font-mono text-xs font-bold text-slate-500 dark:text-slate-400">
          {safeScore}/{max}
        </span>
      </div>
      <div
        className="h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-white/10"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={safeScore}
      >
        <div className={`h-full rounded-full transition-all ${color}`} style={{ width: `${percent}%` }} />
      </div>
      {feedback && (
        <p className="mt-2 text-xs leading-5 text-slate-500 dark:text-slate-400">{feedback}</p>
      )}
    </div>
  )
}

ScoreBar.propTypes = {
  label: PropTypes.string.isRequired,
  score: PropTypes.oneOfType([PropTypes.number, PropTypes.string]),
  max: PropTypes.number,
  feedback: PropTypes.string,
}
