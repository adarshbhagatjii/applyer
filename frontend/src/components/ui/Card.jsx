import PropTypes from 'prop-types'
import { forwardRef } from 'react'
import { cx } from '../../lib/utils'

const Card = forwardRef(function Card(
  { children, className, as: Element = 'section', ...props },
  ref,
) {
  return (
    <Element
      ref={ref}
      className={cx(
        'rounded-3xl border border-white/70 bg-white shadow-panel dark:border-white/10 dark:bg-ink-900',
        className,
      )}
      {...props}
    >
      {children}
    </Element>
  )
})

export default Card

Card.propTypes = {
  children: PropTypes.node.isRequired,
  className: PropTypes.string,
  as: PropTypes.elementType,
}
