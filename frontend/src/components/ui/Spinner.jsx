import PropTypes from 'prop-types'
import { LoaderCircle } from 'lucide-react'
import { cx } from '../../lib/utils'

export default function Spinner({ size = 20, label = 'Loading', className }) {
  return (
    <span className={cx('inline-flex items-center gap-2', className)} role="status" aria-live="polite">
      <LoaderCircle className="animate-spin" size={size} aria-hidden="true" />
      {label && <span className="text-sm text-slate-500 dark:text-slate-400">{label}</span>}
    </span>
  )
}

Spinner.propTypes = {
  size: PropTypes.number,
  label: PropTypes.string,
  className: PropTypes.string,
}
