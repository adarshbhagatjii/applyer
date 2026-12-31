import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { http, HttpResponse } from 'msw'
import { MemoryRouter } from 'react-router-dom'
import { beforeAll, afterAll, afterEach, describe, expect, it, vi } from 'vitest'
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
    expect(screen.getByRole('checkbox', { name: /share this job in explore/i })).toBeChecked()
    await user.type(screen.getByLabelText('Job posting'), 'Too short')
    await user.click(screen.getByRole('button', { name: 'Analyze application' }))
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('at least 20 characters'),
    )
  })

  it('shows an indeterminate message while screenshot analysis is pending', async () => {
    const user = userEvent.setup()
    URL.createObjectURL = vi.fn(() => 'blob:job-preview')
    URL.revokeObjectURL = vi.fn()
    let finishRequest
    server.use(
      http.post('http://localhost:8000/apply/image', () =>
        new Promise((resolve) => {
          finishRequest = () => resolve(HttpResponse.json({ thread_id: 'pending-thread' }))
        }),
      ),
    )
    const { container } = renderPage()

    await screen.findByText('Paste a job posting')
    await user.click(screen.getByRole('tab', { name: 'Upload Screenshot' }))
    await user.upload(
      container.querySelector('input[type="file"]'),
      new File(['image bytes'], 'job.jpg', { type: 'image/jpeg' }),
    )
    await user.click(screen.getByRole('button', { name: 'Analyze screenshot' }))

    expect(await screen.findByText('Uploading and analyzing screenshot')).toBeInTheDocument()
    expect(screen.queryByText('Evaluating')).not.toBeInTheDocument()

    finishRequest()
    await waitFor(() =>
      expect(screen.queryByText('Uploading and analyzing screenshot')).not.toBeInTheDocument(),
    )
  })

  it('sends the unchecked Explore-sharing preference with a text submission', async () => {
    const user = userEvent.setup()
    let submittedBody
    server.use(
      http.post('http://localhost:8000/apply/text', async ({ request }) => {
        submittedBody = await request.json()
        return HttpResponse.json({ thread_id: 'private-thread' })
      }),
    )
    renderPage()

    await screen.findByText('Paste a job posting')
    await user.type(
      screen.getByLabelText('Job posting'),
      'Senior frontend engineer at Northstar Labs. Build accessible React applications.',
    )
    await user.click(screen.getByRole('checkbox', { name: /share this job in explore/i }))
    await user.click(screen.getByRole('button', { name: 'Analyze application' }))

    await waitFor(() => expect(submittedBody?.share_to_explore).toBe(false))
  })
})
