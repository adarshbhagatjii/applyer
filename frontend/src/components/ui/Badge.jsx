import PropTypes from 'prop-types'
import { cx } from '../../lib/utils'

const tones = {
  neutral: 'border-slate-200 bg-slate-100 text-slate-600 dark:border-white/10 dark:bg-white/5 dark:text-slate-300',
  success: 'border-mint-400/30 bg-mint-300/15 text-[#267a67] dark:text-mint-300',
  warning: 'border-amber-300/50 bg-amber-50 text-amber-700 dark:border-amber-400/20 dark:bg-amber-400/10 dark:text-amber-300',
  danger: 'border-red-200 bg-red-50 text-red-700 dark:border-red-400/20 dark:bg-red-400/10 dark:text-red-300',
  info: 'border-sky-200 bg-sky-50 text-sky-700 dark:border-sky-400/20 dark:bg-sky-400/10 dark:text-sky-300',
}

export default function Badge({ children, tone = 'neutral', dot = false, className }) {
  return (
    <span
      className={cx(
        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-bold',
        tones[tone] ?? tones.neutral,
        className,
      )}
    >
      {dot && <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden="true" />}
      {children}
    </span>
  )
}

Badge.propTypes = {
  children: PropTypes.node.isRequired,
  tone: PropTypes.oneOf(['neutral', 'success', 'warning', 'danger', 'info']),
  dot: PropTypes.bool,
  className: PropTypes.string,
}
