import { useMutation, useQueryClient } from '@tanstack/react-query'
import { approveApplication } from '../api/applications'
import { applicationKeys } from './useApplication'

export function useApprove() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ threadId, payload }) => approveApplication(threadId, payload),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({
        queryKey: applicationKeys.detail(variables.threadId),
      })
      queryClient.invalidateQueries({ queryKey: applicationKeys.all })
    },
  })
}
