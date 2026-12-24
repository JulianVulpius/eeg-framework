import axios from 'axios'
import { useToast } from '@/composables/useToast'
import { useGlobalModal } from '@/composables/useGlobalModal'
import i18n from '@/i18n'
import { failureMessage, serverDetail } from '@/utils/apiErrors'
import { recordOfUrl } from '@/utils/recordNames'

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
  const locale = i18n.global.locale?.value ?? i18n.global.locale
  if (locale && config.headers) config.headers['Accept-Language'] = locale
  return config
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

api.interceptors.response.use(
  (response) => {
    settleOnce(response.config, 'resolve', response)
    if (response.config.hideToast !== true) announce(response)
    return response
  },
  async (error) => {
    await readBlobError(error.response)
    settleOnce(error.config, 'reject', error)
    if (error.config?.silentErrors) {
      return Promise.reject(error)
    }

    const { showWarning } = useGlobalModal()
    const t = i18n.global.t
    const code = error.response?.data?.error_code

    if (error.response?.status === 401 || code === 'NOT_AUTHENTICATED') {
      authHandlers.onUnauthenticated?.()
      return Promise.reject(error)
    }
    if (code === 'PASSWORD_CHANGE_REQUIRED') {
      authHandlers.onPasswordChange?.()
      return Promise.reject(error)
    }
    if (code === 'TWO_FACTOR_SETUP_REQUIRED') {
      authHandlers.onSecondFactor?.()
      return Promise.reject(error)
    }
    if (code === 'INVITATION_ENDED' && !error.config?.authRequest) {
      authHandlers.onInvitationEnded?.()
      return Promise.reject(error)
    }
    if (['PLACE_NOT_ALLOWED', 'PARTICIPANTS_ONLY'].includes(code) && !error.config?.authRequest) {
      authHandlers.onUnauthenticated?.()
      return Promise.reject(error)
    }
    if (code === 'KIOSK_ACTIVE') {
      authHandlers.onKiosk?.()
      return Promise.reject(error)
    }
    if (code === 'PERMISSION_DENIED') {
      showWarning(t('auth.no_permission'), t('common.error'))
      return Promise.reject(error)
    }
    if (error.config?.authRequest) {
      return Promise.reject(error)
    }

    if (error.response && error.response.status === 400) {
      if (error.response.data?.error_code === 'PROTECTED_ERROR') {
        showWarning(t('errors.protected_error', { models: error.response.data.blocking_models || '' }), t('common.error'))
      }
      return Promise.reject(error)
    }

    const failure = failureMessage(error)
    showWarning(serverDetail(error) || t(failure.key, failure.params), t('common.error'))
    
    return Promise.reject(error)
  }
)

export const apiErrorMessage = (error, fallback = '') => {
  const data = error?.response?.data
  if (!data) return fallback || error?.message || ''
  if (typeof data === 'string') return data
  const parts = []
  const walk = (value) => {
    if (value == null) return
    if (typeof value === 'string') parts.push(value)
    else if (Array.isArray(value)) value.forEach(walk)
    else if (typeof value === 'object') Object.entries(value).forEach(([key, entry]) => { if (key !== 'error_code') walk(entry) })
  }
  walk(data.detail ?? data.error ?? data)
  return parts.join(' ') || fallback
}

export const reportApiError = (error) => {
  console.error(error)
  const response = error?.response
  if (response?.status === 400 && response.data?.error_code !== 'PROTECTED_ERROR') {
    const { showWarning } = useGlobalModal()
    showWarning(apiErrorMessage(error, i18n.global.t('errors.save_failed')), i18n.global.t('common.error'))
  }
}

export default api