import { apiClient } from './client'

export async function getExploreJobs(params = {}) {
  const { data } = await apiClient.get('/explore', { params })
  return data
}

export async function getExploreJob(jobId) {
  const { data } = await apiClient.get(`/explore/${encodeURIComponent(jobId)}`)
  return data
}

export async function applyToExploreJob(jobId) {
  const { data } = await apiClient.post(`/explore/${encodeURIComponent(jobId)}/apply`)
  return data
}

export async function reportExploreJob(jobId, reason) {
  const { data } = await apiClient.post(
    `/explore/${encodeURIComponent(jobId)}/report`,
    reason ? { reason } : {},
  )
  return data
}
