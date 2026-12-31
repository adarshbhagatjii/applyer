import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  deleteApiKey,
  getSettings,
  saveApiKey,
  testLlm,
  updateSettings,
} from '../api/settings'

export const settingsKey = ['user-settings']

export function useSettings() {
  return useQuery({
    queryKey: settingsKey,
    queryFn: getSettings,
    retry: false,
  })
}

export function useUpdateSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: updateSettings,
    onSuccess: (data) => queryClient.setQueryData(settingsKey, data),
  })
}

export function useSaveApiKey() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: saveApiKey,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: settingsKey }),
  })
}

export function useDeleteApiKey() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: deleteApiKey,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: settingsKey }),
  })
}

export function useTestLlm() {
  return useMutation({ mutationFn: testLlm })
}
