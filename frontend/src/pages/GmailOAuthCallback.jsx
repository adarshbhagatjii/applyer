import { useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useCompleteGmailConnection } from '../hooks/useGmail'
import { notifyError, notifySuccess } from '../lib/notifications'
import { getApiErrorMessage } from '../lib/errors'
import Card from '../components/ui/Card'
import Spinner from '../components/ui/Spinner'

export default function GmailOAuthCallback() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const started = useRef(false)
  const { mutate: completeGmail, isPending } = useCompleteGmailConnection()
  const state = searchParams.get('state')
  const code = searchParams.get('code')
  const googleError = searchParams.get('error')

  useEffect(() => {
    if (started.current) return
    started.current = true
    if (!state || (!code && !googleError)) {
      notifyError('Gmail authorization could not be completed. Please try again.')
      navigate('/profile', { replace: true })
      return
    }

    completeGmail(
      { state, ...(code ? { code } : {}), ...(googleError ? { error: googleError } : {}) },
      {
        onSuccess: (data) => {
          notifySuccess(`Connected Gmail: ${data.email}`)
          navigate('/profile', { replace: true })
        },
        onError: (error) => {
          notifyError(getApiErrorMessage(error))
          navigate('/profile', { replace: true })
        },
      },
    )
  }, [code, completeGmail, googleError, navigate, state])

  if (isPending) {
    return (
      <div className="grid min-h-[50vh] place-items-center">
        <Spinner label="Connecting Gmail" />
      </div>
    )
  }

  return <Card className="mx-auto mt-10 max-w-xl p-6 text-center">Returning to Profile…</Card>
}
