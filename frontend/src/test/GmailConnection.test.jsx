import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest'
import GmailConnection from '../components/profile/GmailConnection'
import { server } from './server'

beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

function renderConnection() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <GmailConnection />
    </QueryClientProvider>,
  )
}

describe('Gmail connection controls', () => {
  it('shows the connected address and supports disconnecting', async () => {
    renderConnection()
    expect(await screen.findByText(/Connected as/)).toHaveTextContent('ada@gmail.com')
    fireEvent.click(screen.getByRole('button', { name: 'Disconnect' }))
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Connect Gmail' })).toBeInTheDocument()
    })
  })
})
