import PropTypes from 'prop-types'
import { Inbox } from 'lucide-react'
import Card from './Card'

export default function EmptyState({
  title = 'Nothing here yet',
  description,
  action,
  icon: Icon = Inbox,
}) {
  return (
    <Card className="grid min-h-64 place-items-center p-8 text-center">
      <div className="max-w-sm">
        <span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-mint-300/20 text-[#2e8d77] dark:text-mint-300">
          <Icon size={22} aria-hidden="true" />
        </span>
        <h2 className="mt-4 font-bold text-ink-900 dark:text-white">{title}</h2>
        {description && (
          <p className="mt-1 text-sm leading-6 text-slate-500 dark:text-slate-400">{description}</p>
        )}
        {action && <div className="mt-5">{action}</div>}
      </div>
    </Card>
  )
}

EmptyState.propTypes = {
  title: PropTypes.string,
  description: PropTypes.string,
  action: PropTypes.node,
  icon: PropTypes.elementType,
}
