import { apiClient } from './client'

export async function getProfile() {
  const { data } = await apiClient.get('/profile')
  return data
}

export async function updateProfile(updates) {
  const { data } = await apiClient.put('/profile', updates)
  return data
}

export async function uploadResume(file, email) {
  const form = new FormData()
  form.append('file', file)
  if (email) form.append('email', email)

  const { data } = await apiClient.post('/profile/resume', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}
