import { useMutation } from '@tanstack/react-query'
import { applyWithImage } from '../api/applications'

export function useApplyImage() {
  return useMutation({
    mutationFn: ({ file, userNotes }) => applyWithImage(file, userNotes),
  })
}
