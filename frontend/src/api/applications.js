import { apiClient } from './client'

export async function applyWithText(text, userNotes) {
  const { data } = await apiClient.post('/apply/text', {
    text,
    ...(userNotes ? { user_notes: userNotes } : {}),
  })
  return data
}

export async function applyWithImage(file, userNotes) {
  const form = new FormData()
  form.append('file', file)
  if (userNotes) form.append('user_notes', userNotes)

  const { data } = await apiClient.post('/apply/image', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function getApplication(threadId) {
  const { data } = await apiClient.get(`/apply/${encodeURIComponent(threadId)}`)
  return data
}

export async function approveApplication(threadId, payload) {
  const { data } = await apiClient.post(
    `/apply/${encodeURIComponent(threadId)}/approve`,
    payload,
  )
  return data
}

export async function getApplications({ status, limit = 20, offset = 0 } = {}) {
  const params = { limit, offset }
  if (status) params.status = status
  const { data } = await apiClient.get('/apply', { params })
  return Array.isArray(data) ? data : (data?.applications ?? [])
}
