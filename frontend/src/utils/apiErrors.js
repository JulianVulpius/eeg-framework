export function failureMessage (error) {
  const response = error?.response
  if (!response) {
    const timedOut = error?.code === 'ECONNABORTED' || error?.code === 'ETIMEDOUT' ||
      /timeout/i.test(String(error?.message || ''))
    return { key: timedOut ? 'errors.timeout' : 'errors.server_unreachable', params: {} }
  }
  const status = Number(response.status) || 0
  if (status === 404) return { key: 'errors.not_found', params: {} }
  if (status === 413) return { key: 'errors.too_large', params: {} }
  if ((status >= 502 && status <= 504) || (status === 500 && isEmpty(response.data))) {
    return { key: 'errors.server_unreachable', params: {} }
  }
  if (status >= 500) return { key: 'errors.server_error', params: { status } }
  const method = String(error?.config?.method || 'get').toLowerCase()
  if (method === 'get' || method === 'head') return { key: 'errors.load_failed', params: {} }
  if (method === 'delete') return { key: 'errors.delete_failed', params: {} }
  return { key: 'errors.save_failed', params: {} }
}

const isEmpty = (data) => data === undefined || data === null || (typeof data === 'string' && !data.trim())

export function serverDetail (error) {
  const data = error?.response?.data
  if (!data || typeof data !== 'object') return ''
  const text = data.detail ?? data.message
  return typeof text === 'string' && text.trim() && text.length <= 500 ? text.trim() : ''
}

export function isRefused (error) {
  const status = Number(error?.response?.status) || 0
  return status >= 400 && status < 500 && ![401, 408, 409, 429].includes(status)
}
