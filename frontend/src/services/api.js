import axios from 'axios'
import { useToast } from '@/composables/useToast'
import { useGlobalModal } from '@/composables/useGlobalModal'
import i18n, { askInLanguage } from '@/i18n'
import { failureMessage, serverDetail } from '@/utils/apiErrors'
import { recordOfUrl } from '@/utils/ui/recordNames'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/',
  timeout: 25000,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
  withXSRFToken: true,
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken'
})

const authHandlers = {}
export const setAuthHandlers = (handlers) => Object.assign(authHandlers, handlers)

const running = new Map()

const sendOnce = (config) => {
  const key = `${config.url} ${JSON.stringify(config.data ?? null)}`
  const first = running.get(key)
  if (first) {
    config.hideToast = true
    config.adapter = () => first.promise
    return
  }
  const entry = {}
  entry.promise = new Promise((resolve, reject) => { Object.assign(entry, { resolve, reject }) })
  entry.promise.catch(() => {})
  running.set(key, entry)
  config.onceKey = key
}

const settleOnce = (config, how, value) => {
  const entry = running.get(config?.onceKey)
  if (!entry) return
  running.delete(config.onceKey)
  entry[how](value)
}

api.interceptors.request.use((config) => {
  if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
    config.timeout = 0
  } else if (config.method === 'post') {
    sendOnce(config)
  }
  return askInLanguage(config)
})

const DONE = { post: 'created', put: 'updated', patch: 'updated', delete: 'deleted' }

const announce = (response) => {
  const done = DONE[response.config.method.toLowerCase()]
  if (!done) return
  const t = i18n.global.t
  const record = recordOfUrl(response.config.url)
  const name = String(response.data?.name || response.data?.identifier || response.data?.username || '')
  const kind = record && t(`records.${record}.name`)
  const what = kind && name ? t('toast.what', { kind, name: name.length > 40 ? `${name.slice(0, 39)}…` : name }) : kind
  useToast().showToast(what ? t(`toast.${done}_named`, { what }) : t(`toast.${done}`), done === 'deleted' ? 'deleted' : 'success')
}

const readBlobError = async (response) => {
  if (typeof response?.data?.text !== 'function') return
  const text = await response.data.text()
  try {
    response.data = JSON.parse(text)
  } catch {
    response.data = text
  }
}

const HANDLERS = {
  NOT_AUTHENTICATED: 'onUnauthenticated', PASSWORD_CHANGE_REQUIRED: 'onPasswordChange', TWO_FACTOR_SETUP_REQUIRED: 'onSecondFactor',
  INVITATION_ENDED: 'onInvitationEnded', PLACE_NOT_ALLOWED: 'onUnauthenticated', PARTICIPANTS_ONLY: 'onUnauthenticated', KIOSK_ACTIVE: 'onKiosk'
}
const QUIET_AT_LOGIN = ['INVITATION_ENDED', 'PLACE_NOT_ALLOWED', 'PARTICIPANTS_ONLY']

const handlerFor = (error, code) => {
  if (error.response?.status === 401) return error.config?.isLogout ? undefined : 'onUnauthenticated'
  return error.config?.authRequest && QUIET_AT_LOGIN.includes(code) ? undefined : HANDLERS[code]
}

const problemText = (error, code) => {
  const t = i18n.global.t
  if (code === 'PERMISSION_DENIED') return t('auth.no_permission')
  if (error.config?.authRequest) return ''
  if (error.response?.status === 400) {
    return code === 'PROTECTED_ERROR' ? t('errors.protected_error', { models: error.response.data.blocking_models || '' }) : ''
  }
  const failure = failureMessage(error)
  return serverDetail(error) || t(failure.key, failure.params)
}

const react = (error) => {
  const code = error.response?.data?.error_code
  const handler = handlerFor(error, code)
  if (handler) {
    authHandlers[handler]?.()
    return
  }
  const text = problemText(error, code)
  if (text) useGlobalModal().showWarning(text, i18n.global.t('common.error'))
}

api.interceptors.response.use(
  (response) => {
    settleOnce(response.config, 'resolve', response)
    if (response.config.hideToast !== true) announce(response)
    return response
  },
  async (error) => {
    await readBlobError(error.response)
    settleOnce(error.config, 'reject', error)
    if (error.response?.data?.error_code === 'SESSION_REASSIGNED') authHandlers.onReassigned?.(error.response.data)
    else if (!error.config?.silentErrors) react(error)
    return Promise.reject(error)
  }
)

const UNIQUE_SET = /\bname\b.*(unique set|eindeutige Menge)/

export const apiErrorMessage = (error, fallback = '') => {
  const data = error?.response?.data
  if (!data) return fallback || error?.message || ''
  if (typeof data === 'string') return data
  const parts = []
  const walk = (value) => {
    if (value == null) return
    if (typeof value === 'string') parts.push(UNIQUE_SET.test(value) ? i18n.global.t('errors.duplicate_entry') : value)
    else if (Array.isArray(value)) value.forEach(walk)
    else if (typeof value === 'object') Object.entries(value).forEach(([key, entry]) => { if (key !== 'error_code') walk(entry) })
  }
  walk(data.detail ?? data.error ?? data)
  return parts.join(' ') || fallback
}

export const failureText = (error, fallback = '') =>
  problemText(error, error.response?.data?.error_code) || apiErrorMessage(error, fallback)

export const reportApiError = (error) => {
  console.error(error)
  const response = error?.response
  if (response?.status === 400 && response.data?.error_code !== 'PROTECTED_ERROR') {
    const { showWarning } = useGlobalModal()
    showWarning(apiErrorMessage(error, i18n.global.t('errors.save_failed')), i18n.global.t('common.error'))
  }
}

export default api
