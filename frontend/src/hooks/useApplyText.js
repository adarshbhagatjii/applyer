import { useMutation } from '@tanstack/react-query'
import { applyWithText } from '../api/applications'

export function useApplyText() {
  return useMutation({
    mutationFn: ({ text, userNotes }) => applyWithText(text, userNotes),
  })
}
