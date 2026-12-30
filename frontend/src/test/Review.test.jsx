import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { http, HttpResponse } from 'msw'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeAll, afterAll, afterEach, describe, expect, it } from 'vitest'
import Review from '../pages/Review'
import { application } from '../mocks/handlers'
import { server } from './server'

beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

function renderReview() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/apply/demo-thread']}>
        <Routes>
          <Route path="/apply/:threadId" element={<Review />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('Review approval flow', () => {
  it('submits an edit with changed subject and body', async () => {
    const user = userEvent.setup()
    renderReview()
    const subject = await screen.findByLabelText('Subject')
    await user.clear(subject)
    await user.type(subject, 'Edited subject')
    await user.click(screen.getByRole('button', { name: 'Approve Dry Run' }))
    expect(await screen.findByText('Confirm approval')).toBeInTheDocument()
    expect(screen.getByText('DRY RUN — no email will be sent')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Confirm' }))
    await waitFor(() => expect(screen.queryByText('Confirm approval')).toBeNull())
  })

  it('submits rejection feedback', async () => {
    const user = userEvent.setup()
    renderReview()
    await screen.findByText('Extracted Job Info')
    await user.click(screen.getByRole('button', { name: 'Reject' }))
    const feedback = await screen.findByLabelText('Feedback')
    await user.type(feedback, 'Role is not a fit')
    await user.click(screen.getByRole('button', { name: 'Reject application' }))
    await waitFor(() => expect(screen.queryByText('Reject application')).toBeNull())
  })

  it('disables live approval until Gmail is connected', async () => {
    server.use(
        http.get('http://localhost:8000/apply/demo-thread', () =>
          HttpResponse.json({ ...application, effective_dry_run: false, live_send_allowed: true }),
      ),
      http.get('http://localhost:8000/email/status', () =>
        HttpResponse.json({ connected: false, email: null }),
      ),
    )
    renderReview()
    const approveButton = await screen.findByRole('button', { name: 'Approve & Send' })
    await waitFor(() => expect(approveButton).toBeDisabled())
  })
})
