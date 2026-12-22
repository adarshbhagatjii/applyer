import { useQuery } from '@tanstack/react-query'
import { getApplication } from '../api/applications'

export const applicationKeys = {
  all: ['applications'],
  detail: (threadId) => ['applications', threadId],
}

export function useApplication(threadId, options = {}) {
  return useQuery({
    queryKey: applicationKeys.detail(threadId),
    queryFn: () => getApplication(threadId),
    enabled: Boolean(threadId),
    refetchInterval: (query) => {
      const status = query.state.data?.status
      const normalized = String(status ?? '').toLowerCase()
      const stoppedStatus =
        normalized === 'awaiting_approval' ||
        normalized === 'sent' ||
        normalized === 'dry_run_sent' ||
        normalized === 'completed' ||
        normalized === 'rejected' ||
        normalized === 'failed'
      const processingStatus =
        normalized === 'processing' ||
        ['started', 'extracting', 'validating', 'matching', 'generating', 'correcting', 'evaluating', 'sending'].includes(normalized)
      return processingStatus && !stoppedStatus ? 3000 : false
    },
    ...options,
  })
}
