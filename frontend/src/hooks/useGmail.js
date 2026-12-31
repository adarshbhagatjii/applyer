import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  completeGmailConnection,
  connectGmail,
  disconnectGmail,
  getGmailStatus,
} from '../api/email'
import { settingsKey } from './useSettings'

export const gmailKeys = {
  status: ['gmail', 'status'],
}

export function useGmailStatus() {
  return useQuery({
    queryKey: gmailKeys.status,
    queryFn: getGmailStatus,
    retry: false,
  })
}

export function useConnectGmail() {
  return useMutation({ mutationFn: connectGmail })
}

export function useCompleteGmailConnection() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: completeGmailConnection,
    onSuccess: (data) => {
      queryClient.setQueryData(gmailKeys.status, data)
      queryClient.invalidateQueries({ queryKey: settingsKey })
    },
  })
}

export function useDisconnectGmail() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: disconnectGmail,
    onSuccess: (data) => {
      queryClient.setQueryData(gmailKeys.status, data)
      queryClient.invalidateQueries({ queryKey: settingsKey })
    },
  })
}
