export function cx(...values) {
  return values.filter(Boolean).join(' ')
}

export function toArray(value) {
  return Array.isArray(value) ? value : []
}

export function wordCount(value) {
  const text = typeof value === 'string' ? value.trim() : ''
  return text ? text.split(/\s+/).length : 0
}
