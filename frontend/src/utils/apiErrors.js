const isEmpty = (data) => data === undefined || data === null || (typeof data === 'string' && !data.trim())
const isTimeout = (error) => ['ECONNABORTED', 'ETIMEDOUT'].includes(error?.code) || /timeout/i.test(String(error?.message || ''))

const BY_STATUS = { 404: 'not_found', 413: 'too_large', 502: 'server_unreachable', 503: 'server_unreachable', 504: 'server_unreachable' }
const BY_METHOD = { get: 'load_failed', head: 'load_failed', delete: 'delete_failed' }

function failureKind (error) {
  const { response } = error || {}
  if (!response) return isTimeout(error) ? 'timeout' : 'server_unreachable'
  const status = Number(response.status) || 0
  if (BY_STATUS[status]) return BY_STATUS[status]
  if (status === 500 && isEmpty(response.data)) return 'server_unreachable'
  if (status >= 500) return 'server_error'
  return BY_METHOD[String(error.config?.method || 'get').toLowerCase()] || 'save_failed'
}

export function failureMessage (error) {
  const kind = failureKind(error)
  return { key: `errors.${kind}`, params: kind === 'server_error' ? { status: Number(error.response.status) } : {} }
}

export const isConnectionLost = (error) => Boolean(error?.isAxiosError) && ['server_unreachable', 'timeout'].includes(failureKind(error))

export function serverDetail (error) {
  const data = error?.response?.data
  if (!data || typeof data !== 'object') return ''
  const text = data.detail ?? data.message
  return typeof text === 'string' && text.trim() && text.length <= 500 ? text.trim() : ''
}

export function isRefused (error) {
  const status = Number(error?.response?.status) || 0
  const isKiosk = error?.response?.data?.error_code === 'KIOSK_ACTIVE'
  return status >= 400 && status < 500 && ![401, 408, 409, 429].includes(status) && !isKiosk
}
