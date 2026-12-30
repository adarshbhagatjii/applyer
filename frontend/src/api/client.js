import axios from 'axios'
import { getApiErrorMessage } from '../lib/errors'
import { getSessionApiKey } from './llmKey'

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 300_000,
  headers: {
    Accept: 'application/json',
  },
})

apiClient.interceptors.request.use((config) => {
  const token =
    typeof localStorage !== 'undefined'
      ? localStorage.getItem('ai-job-applier-token')
      : null
  if (token) config.headers.Authorization = `Bearer ${token}`
  const url = String(config.url || '')
  if (
    url === '/apply/text'
    || url === '/apply/image'
    || /^\/explore\/\d+\/apply$/.test(url)
    || url === '/settings/test-llm'
  ) {
    const apiKey = getSessionApiKey()
    if (apiKey) config.headers['X-LLM-API-Key'] = apiKey
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const readableError = new Error(getApiErrorMessage(error))
    readableError.original = error
    readableError.status = error?.response?.status ?? null
    readableError.details = error?.response?.data?.detail ?? null
    return Promise.reject(readableError)
  },
)
