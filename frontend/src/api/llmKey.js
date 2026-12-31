let sessionApiKey = ''

export function getSessionApiKey() {
  return sessionApiKey
}

export function setSessionApiKey(value) {
  sessionApiKey = value
}

export function clearSessionApiKey() {
  sessionApiKey = ''
}
