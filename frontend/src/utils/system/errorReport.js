export const MAX_REPORTS = 5
const IGNORED = [
  /ResizeObserver loop/i,
  /^Script error\.?$/i
]

export function describeError (error) {
  if (error == null) return { message: '', stack: '' }
  if (typeof error === 'string') return { message: error.slice(0, 500), stack: '' }
  const name = error.name && error.name !== 'Error' ? `${error.name}: ` : ''
  let message = typeof error.message === 'string' ? error.message : ''
  if (!message) {
    try { message = JSON.stringify(error) ?? String(error) } catch { message = String(error) }
  }
  return {
    message: `${name}${message}`.slice(0, 500),
    stack: typeof error.stack === 'string' ? error.stack.slice(0, 1500) : ''
  }
}

export function isRequestError (error) {
  return Boolean(error && (error.isAxiosError || error.name === 'AxiosError' || error.name === 'CanceledError'))
}

export function shouldReport (message, seen) {
  if (!message || IGNORED.some(pattern => pattern.test(message))) return false
  return !seen.has(message) && seen.size < MAX_REPORTS
}

export function watchErrors (app, browser, tell) {
  app.config.errorHandler = (error, _instance, info) => {
    console.error(error)
    tell(error, 'vue', info)
  }
  browser.addEventListener('unhandledrejection', (event) => tell(event.reason, 'promise'))
  browser.addEventListener('error', (event) => tell(event.error || event.message, 'window'))
}

export function createReporter (send) {
  const seen = new Set()
  return (error, source, info = '', path = '') => {
    if (isRequestError(error)) return false
    const { message, stack } = describeError(error)
    if (!shouldReport(message, seen)) return false
    seen.add(message)
    try {
      Promise.resolve(send({ message, source, info: String(info || ''), path, stack })).catch(() => {})
    } catch {}
    return true
  }
}
