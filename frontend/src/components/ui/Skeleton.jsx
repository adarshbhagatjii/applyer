import PropTypes from 'prop-types'
import { cx } from '../../lib/utils'

export default function Skeleton({ className }) {
  return (
    <div
      className={cx(
        'animate-pulse rounded-xl bg-slate-200/80 dark:bg-white/10',
        className,
      )}
      aria-hidden="true"
    />
  )
}

Skeleton.propTypes = {
  className: PropTypes.string,
}
