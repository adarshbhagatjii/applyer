import { useEffect, useMemo, useState } from 'react'
import PropTypes from 'prop-types'
import { getCurrentUser } from '../api/auth'
import { clearSessionApiKey } from '../api/llmKey'
import { AuthContext } from './auth-context'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('ai-job-applier-token')
    if (!token) {
      setIsLoading(false)
      return
    }
    getCurrentUser()
      .then(setUser)
      .catch(() => {
        localStorage.removeItem('ai-job-applier-token')
        setUser(null)
      })
      .finally(() => setIsLoading(false))
  }, [])

  const setSession = (session) => {
    clearSessionApiKey()
    localStorage.setItem('ai-job-applier-token', session.access_token)
    localStorage.setItem('ai-job-applier-user', JSON.stringify(session.user))
    setUser(session.user)
  }

  const signOut = () => {
    clearSessionApiKey()
    localStorage.removeItem('ai-job-applier-token')
    localStorage.removeItem('ai-job-applier-user')
    setUser(null)
  }

  const value = useMemo(
    () => ({ user, isAuthenticated: Boolean(user), isLoading, setSession, signOut }),
    [user, isLoading],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

AuthProvider.propTypes = {
  children: PropTypes.node.isRequired,
}

