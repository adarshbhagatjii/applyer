import { useConnectGmail, useDisconnectGmail, useGmailStatus } from '../../hooks/useGmail'
import { getApiErrorMessage } from '../../lib/errors'
import { notifyError, notifySuccess } from '../../lib/notifications'
import Button from '../ui/Button'
import Card from '../ui/Card'

export default function GmailConnection() {
  const status = useGmailStatus()
  const connect = useConnectGmail()
  const disconnect = useDisconnectGmail()
  const connected = status.data?.connected === true

  const beginConnect = () => {
    connect.mutate(undefined, {
      onSuccess: (data) => window.location.assign(data.authorization_url),
      onError: (error) => notifyError(getApiErrorMessage(error)),
    })
  }

  const handleDisconnect = () => {
    disconnect.mutate(undefined, {
      onSuccess: () => notifySuccess('Gmail disconnected.'),
      onError: (error) => notifyError(getApiErrorMessage(error)),
    })
  }

  return (
    <Card className="flex flex-col gap-4 rounded-2xl p-5 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h2 className="font-bold">Gmail sending account</h2>
        {status.isLoading ? (
          <p className="mt-1 text-sm text-slate-500">Checking connection…</p>
        ) : status.isError ? (
          <p className="mt-1 text-sm text-red-600" role="alert">
            {getApiErrorMessage(status.error)}
          </p>
        ) : connected ? (
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            Connected as <span className="font-semibold">{status.data.email}</span>
          </p>
        ) : (
          <p className="mt-1 text-sm text-slate-500">
            Connect the Gmail account you want to send approved applications from.
          </p>
        )}
      </div>
      {connected ? (
        <Button
          variant="secondary"
          onClick={handleDisconnect}
          isLoading={disconnect.isPending}
        >
          Disconnect
        </Button>
      ) : (
        <Button
          onClick={beginConnect}
          isLoading={connect.isPending}
          disabled={status.isLoading || status.isError}
        >
          Connect Gmail
        </Button>
      )}
    </Card>
  )
}
