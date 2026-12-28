import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { http, HttpResponse } from 'msw'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest'
import Explore from '../pages/Explore'
import ExploreDetail from '../pages/ExploreDetail'
import { server } from './server'

beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

function renderExplore(path = '/explore') {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/explore" element={<Explore />} />
          <Route path="/explore/:jobId" element={<ExploreDetail />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('Explore job board', () => {
  it('shows a job card and pagination data from the authenticated feed', async () => {
    renderExplore()
    expect(await screen.findByRole('heading', { name: 'Senior Frontend Engineer' })).toBeInTheDocument()
    expect(screen.getByText('Northstar Labs')).toBeInTheDocument()
    expect(screen.getByText(/verify every job and employer/i)).toBeInTheDocument()
  })

  it('shows the employer link for a link-only Explore application', async () => {
    const user = userEvent.setup()
    server.use(
      http.post('http://localhost:8000/explore/1/apply', () =>
        HttpResponse.json({
          apply_link: 'https://jobs.example/apply/1',
          status: 'external_application',
          message: 'Open the application link',
          applied: true,
        }),
      ),
    )
    renderExplore('/explore/1')

    await user.click(await screen.findByRole('button', { name: 'Apply' }))
    const link = await screen.findByRole('link', { name: 'Open employer application link' })
    expect(link).toHaveAttribute('href', 'https://jobs.example/apply/1')
    await waitFor(() => expect(screen.getByText('Applied')).toBeInTheDocument())
  })

  it('marks jobs already applied to', async () => {
    server.use(
      http.get('http://localhost:8000/explore/1', () =>
        HttpResponse.json({
          id: 1,
          title: 'Senior Frontend Engineer',
          company: 'Northstar Labs',
          description: 'Build accessible interfaces.',
          applied: true,
          status: 'active',
          created_at: new Date().toISOString(),
        }),
      ),
    )
    renderExplore('/explore/1')
    expect(await screen.findByText('Applied')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Apply' })).not.toBeInTheDocument()
  })
})
