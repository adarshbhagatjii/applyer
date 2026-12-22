import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import { beforeAll, afterAll, afterEach, describe, expect, it } from 'vitest'
import NewApplication from '../pages/NewApplication'
import { server } from './server'

beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <NewApplication />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('New Application validation', () => {
  it('rejects text shorter than 20 characters', async () => {
    const user = userEvent.setup()
    renderPage()
    await screen.findByText('Paste a job posting')
    await user.type(screen.getByLabelText('Job posting'), 'Too short')
    await user.click(screen.getByRole('button', { name: 'Analyze application' }))
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('at least 20 characters'),
    )
  })
})
