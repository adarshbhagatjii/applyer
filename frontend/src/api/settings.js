import { apiClient } from './client'

export async function getSettings() {
  const { data } = await apiClient.get('/settings')
  return data
}

export async function updateSettings(payload) {
  const { data } = await apiClient.put('/settings', payload)
  return data
}

export async function saveApiKey(apiKey) {
  const { data } = await apiClient.put('/settings/api-key', { api_key: apiKey })
  return data
}

export async function deleteApiKey(provider) {
  await apiClient.delete(`/settings/api-key/${encodeURIComponent(provider)}`)
}

export async function testLlm(payload) {
  const { data } = await apiClient.post('/settings/test-llm', payload)
  return data
}
