import axios from 'axios'
import { getApiErrorMessage } from '../lib/errors'

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 300_000,
  headers: {
    Accept: 'application/json',
  },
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
