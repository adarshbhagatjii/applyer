import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest'
import GmailOAuthCallback from '../pages/GmailOAuthCallback'
import { server } from './server'

beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

describe('Gmail OAuth redirect', () => {
  it('posts the returned authorization data and returns to Profile', async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={['/oauth/gmail?code=mock-code&state=mock-state']}>
          <Routes>
            <Route path="/oauth/gmail" element={<GmailOAuthCallback />} />
            <Route path="/profile" element={<h1>Profile destination</h1>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    )
    expect(await screen.findByText('Profile destination')).toBeInTheDocument()
  })
})
