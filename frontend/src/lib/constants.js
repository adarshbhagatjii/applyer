export const STATUS = Object.freeze({
  PROCESSING: 'processing',
  NEEDS_USER_INPUT: 'needs_user_input',
  AWAITING_APPROVAL: 'awaiting_approval',
  SENT: 'sent',
  DRY_RUN_SENT: 'dry_run_sent',
  REJECTED: 'rejected',
  FAILED: 'failed',
})

export function statusLabel(status) {
  const labels = {
    [STATUS.PROCESSING]: 'Processing',
    [STATUS.NEEDS_USER_INPUT]: 'Needs input',
    [STATUS.AWAITING_APPROVAL]: 'Awaiting approval',
    [STATUS.SENT]: 'Sent',
    [STATUS.DRY_RUN_SENT]: 'Dry-run logged',
    [STATUS.REJECTED]: 'Rejected',
    [STATUS.FAILED]: 'Failed',
  }
  return labels[status] ?? (status ? String(status).replaceAll('_', ' ') : 'Unknown')
}
