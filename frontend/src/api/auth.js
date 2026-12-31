import { apiClient } from './client'

export async function signup(payload) {
  const { data } = await apiClient.post('/auth/signup', payload)
  return data
}

export async function login(payload) {
  const { data } = await apiClient.post('/auth/login', payload)
  return data
}

export async function getCurrentUser() {
  const { data } = await apiClient.get('/auth/me')
  return data
}

export async function logoutRequest() {
  const { data } = await apiClient.post('/auth/logout')
  return data
}
