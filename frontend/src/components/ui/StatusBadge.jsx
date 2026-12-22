import PropTypes from 'prop-types'
import Badge from './Badge'
import { STATUS, statusLabel } from '../../lib/constants'

const statusConfig = {
  [STATUS.PROCESSING]: { label: 'Processing', tone: 'info', dot: true },
  [STATUS.NEEDS_USER_INPUT]: { label: 'Needs input', tone: 'warning', dot: true },
  [STATUS.AWAITING_APPROVAL]: { label: 'Awaiting approval', tone: 'warning', dot: true },
  [STATUS.SENT]: { label: 'Sent', tone: 'success', dot: true },
  [STATUS.DRY_RUN_SENT]: { label: 'Dry-run logged', tone: 'success', dot: true },
  [STATUS.REJECTED]: { label: 'Rejected', tone: 'danger', dot: true },
  [STATUS.FAILED]: { label: 'Failed', tone: 'danger', dot: true },
}

export default function StatusBadge({ status }) {
  const config = statusConfig[status] ?? {
    label: statusLabel(status),
    tone: 'neutral',
    dot: false,
  }
  return (
    <Badge tone={config.tone} dot={config.dot}>
      {config.label}
    </Badge>
  )
}

StatusBadge.propTypes = {
  status: PropTypes.string,
}
