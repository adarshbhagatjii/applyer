export function getApiErrorMessage(error, fallback = 'Something went wrong.') {
  const detail = error?.response?.data?.detail

  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail)) {
    return detail
      .map((item) => item?.msg || item?.message)
      .filter(Boolean)
      .join('. ')
  }
  if (typeof error?.message === 'string' && error.message.trim()) return error.message
  return fallback
}

export function getSuggestedAction(error) {
  const message = getApiErrorMessage(error).toLowerCase()
  if (message.includes('no profile')) return 'Upload a resume from the Profile page.'
  if (message.includes('email') && message.includes('hr')) {
    return 'Add the recruiter email or provide the full posting details.'
  }
  if (message.includes('duplicate')) return 'Open the existing application in History.'
  if (message.includes('rate')) return 'Wait until the daily email limit resets.'
  if (message.includes('validation')) return 'Check the extracted details before retrying.'
  return 'Review the message and try again.'
}
