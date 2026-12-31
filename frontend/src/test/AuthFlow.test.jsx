import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { login, signup } from '../api/auth'
import { AuthContext } from '../context/auth-context'
import Login from '../pages/Login'
import Signup from '../pages/Signup'

vi.mock('../api/auth', () => ({
  login: vi.fn(),
  signup: vi.fn(),
}))

function renderAuthPage(path, page) {
  return render(
    <AuthContext.Provider value={{ isAuthenticated: false, setSession: vi.fn() }}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path={path} element={page} />
          <Route path="/dashboard" element={<h1>Dashboard</h1>} />
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

describe('Authentication flow', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('navigates to the dashboard after login', async () => {
    login.mockResolvedValue({ access_token: 'token', user: {} })
    const user = userEvent.setup()
    renderAuthPage('/login', <Login />)

    await user.type(screen.getByLabelText(/email/i), 'person@example.com')
    await user.type(screen.getByLabelText(/password/i), 'password')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
  })

  it('navigates to the dashboard after signup', async () => {
    signup.mockResolvedValue({ access_token: 'token', user: {} })
    const user = userEvent.setup()
    renderAuthPage('/signup', <Signup />)

    await user.type(screen.getByLabelText(/full name/i), 'Person Name')
    await user.type(screen.getByLabelText(/email/i), 'person@example.com')
    await user.type(screen.getByLabelText(/password/i), 'password123')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
  })
})
