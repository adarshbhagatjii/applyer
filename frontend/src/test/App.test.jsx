import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../App'

afterEach(() => {
  document.documentElement.classList.remove('dark')
  vi.unstubAllGlobals()
})

describe('App routes', () => {
  it('opens the landing page at the root URL', () => {
    render(
      <MemoryRouter initialEntries={['/']}>
        <App />
      </MemoryRouter>,
    )

    expect(screen.getByRole('heading', { name: /apply smarter/i })).toBeInTheDocument()
  })

  it('toggles dark and light theme from the landing page', async () => {
    const user = userEvent.setup()
    const store = new Map()
    vi.stubGlobal('localStorage', {
      getItem: (key) => store.get(key) ?? null,
      setItem: (key, value) => store.set(key, String(value)),
      removeItem: (key) => store.delete(key),
    })

    render(
      <MemoryRouter initialEntries={['/']}>
        <App />
      </MemoryRouter>,
    )

    const toggleButtons = screen.getAllByRole('button', { name: /switch to dark mode/i })
    await user.click(toggleButtons[0])

    expect(document.documentElement.classList.contains('dark')).toBe(true)
    expect(store.get('ai-job-applier-theme')).toBe('dark')

    await user.click(screen.getAllByRole('button', { name: /switch to light mode/i })[0])
    expect(document.documentElement.classList.contains('dark')).toBe(false)
    expect(store.get('ai-job-applier-theme')).toBe('light')
  })
})
