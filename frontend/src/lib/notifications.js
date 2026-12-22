import { toast } from 'sonner'

export function notifySuccess(message, options) {
  toast.success(message, options)
}

export function notifyError(message, options) {
  toast.error(message, options)
}

export { toast }
