import axios from 'axios'
import { useToast } from '@/composables/useToast'
import { useGlobalModal } from '@/composables/useGlobalModal'
import i18n from '@/i18n'
import { failureMessage, serverDetail } from '@/utils/apiErrors'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/',
  timeout: 5000,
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

api.interceptors.request.use((config) => {
  if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
    config.timeout = 0
  }
  const locale = i18n.global.locale?.value ?? i18n.global.locale
  if (locale && config.headers) config.headers['Accept-Language'] = locale
  return config
})

api.interceptors.response.use(
  (response) => {
    const method = response.config.method.toLowerCase()
    const shouldShowToast = response.config.hideToast !== true
    
    if (shouldShowToast) {
      const { showToast } = useToast()
      const t = i18n.global.t

      if (method === 'post') {
        showToast(t('toast.created'), 'success')
      } else if (['put', 'patch'].includes(method)) {
        showToast(t('toast.updated'), 'success')
      } else if (method === 'delete') {
        showToast(t('toast.deleted'), 'deleted')
      }
    }

    return response
  },
  (error) => {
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
    else if (typeof value === 'object') Object.values(value).forEach(walk)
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