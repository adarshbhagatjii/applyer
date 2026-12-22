import { describe, expect, it } from 'vitest'
import { getApiErrorMessage } from '../lib/errors'
import { apiClient } from '../api/client'

describe('API error handling', () => {
  it('turns FastAPI detail strings into readable messages', () => {
    const error = { response: { data: { detail: 'No profile found.' } } }
    expect(getApiErrorMessage(error)).toBe('No profile found.')
  })

  it('turns validation detail arrays into a readable message', () => {
    const error = {
      response: {
        data: {
          detail: [{ msg: 'Text is required' }, { msg: 'Text is too short' }],
        },
      },
    }
    expect(getApiErrorMessage(error)).toBe('Text is required. Text is too short')
  })

  it('axios interceptor rejects with a readable Error', async () => {
    apiClient.defaults.adapter = async (config) =>
      Promise.reject({
        config,
        isAxiosError: true,
        toJSON: () => ({}),
        response: {
          status: 400,
          data: { detail: 'No profile found. Please upload a resume first.' },
          headers: {},
          statusText: 'Bad Request',
        },
      })

    await expect(apiClient.get('/profile')).rejects.toMatchObject({
      message: 'No profile found. Please upload a resume first.',
      status: 400,
    })
  })
})
