import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getProfile, updateProfile, uploadResume } from '../api/profile'

export const profileKeys = {
  all: ['profile'],
  active: ['profile', 'active'],
}

export function useProfile() {
  return useQuery({
    queryKey: profileKeys.active,
    queryFn: getProfile,
    retry: false,
  })
}

export function useUploadResume() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ file, email }) => uploadResume(file, email),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: profileKeys.all }),
  })
}

export function useUpdateProfile() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: updateProfile,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: profileKeys.all }),
  })
}
