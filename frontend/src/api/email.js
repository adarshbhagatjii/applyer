import { apiClient } from './client'

export async function getGmailStatus() {
  const { data } = await apiClient.get('/email/status')
  return data
}

export async function connectGmail() {
  const { data } = await apiClient.post('/email/connect')
  return data
}

export async function completeGmailConnection(payload) {
  const { data } = await apiClient.post('/email/callback', payload)
  return data
}

export async function disconnectGmail() {
  const { data } = await apiClient.delete('/email/disconnect')
  return data
}
