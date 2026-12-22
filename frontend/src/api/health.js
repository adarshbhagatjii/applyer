import { apiClient } from './client'

export async function getHealth() {
  const { data } = await apiClient.get('/health')
  return data
}

export async function getDetailedHealth() {
  const { data } = await apiClient.get('/health/detailed')
  return data
}
