import { computed, ref } from 'vue'
import api from '@/services/api'
import { languageOfInstallation } from '@/config/languageConfig'
import { chosenLanguage, loadLocaleMessages } from '@/i18n'
import { LEVEL_RANK, anyAreasForPath, areaForPath, grantAllows, roleLevel } from '@/utils/permissions'
import { withDefaults } from '@/utils/preferences'
import { routeHidden } from '@/utils/modules'

const user = ref(null)
const needsSetup = ref(false)
const version = ref('')
export const DEFAULT_APP_SETTINGS = Object.freeze({ categories_required: false, idle_logout_minutes: 30, hidden_modules: [] })
const loaded = ref(false)
let loading = null
const publicPasswordRules = ref(null)
const publicLabPreferences = ref(null)

const setUser = async (data) => {
  user.value = data
  if (data?.language) await loadLocaleMessages(data.language)
  return data
}

export function useAuth() {
  const isLoggedIn = computed(() => !!user.value)
  const isAdmin = computed(() => !!user.value?.is_admin)
  const kioskSession = computed(() => user.value?.kiosk_session ?? null)
  const isSubjectOnly = computed(() => !!user.value?.subject_only)
  const subject = computed(() => user.value?.subject ?? null)
  const viewAs = computed(() => user.value?.view_as ?? null)
  const realIsAdmin = computed(() => !!user.value?.real_is_admin)
  const appSettings = computed(() => ({ ...DEFAULT_APP_SETTINGS, ...(user.value?.app_settings || {}) }))
  const passwordRules = computed(() => user.value?.password_rules || publicPasswordRules.value || null)
  const preferences = computed(() => withDefaults(user.value?.preferences))
  const labPreferences = computed(() => withDefaults(user.value?.lab_preferences || publicLabPreferences.value))

  const can = (area, level = 'view', scope = null) => {
    if (!user.value) return false
    if (user.value.is_admin) return true
    if (!area) return true
    const own = roleLevel(user.value.levels, area)
    if (LEVEL_RANK[own] >= LEVEL_RANK[level]) return true
    return grantAllows(user.value.study_grants, area, level, scope)
  }

  const canSomewhere = (area, level = 'view') =>
    can(area, level) || (user.value?.study_grants || []).some(g => LEVEL_RANK[roleLevel(g.levels, area)] >= LEVEL_RANK[level])

  const onlyOwn = (area) => !user.value?.is_admin && (user.value?.own || []).includes(area)

  const canOpen = (path) => {
    const any = anyAreasForPath(path)
    if (any) return any.areas.some(area => canSomewhere(area, any.level))
    return can(areaForPath(path), 'view')
  }

  const isHidden = (path) => routeHidden(path, appSettings.value.hidden_modules)
  const offers = (path) => canOpen(path) && !isHidden(path)

  const refresh = async () => {
    const res = await api.get('auth/state/', { authRequest: true })
    needsSetup.value = res.data.needs_setup
    version.value = res.data.version || ''
    if (res.data.password_rules) publicPasswordRules.value = res.data.password_rules
    if (res.data.lab_preferences) publicLabPreferences.value = res.data.lab_preferences
    const installed = languageOfInstallation(res.data, chosenLanguage())
    if (installed) await loadLocaleMessages(installed, false)
    await setUser(res.data.user)
    loaded.value = true
    return res.data
  }

  const ensureLoaded = () => {
    if (loaded.value) return Promise.resolve()
    if (!loading) loading = refresh().catch(() => { loaded.value = true }).finally(() => { loading = null })
    return loading
  }

  const login = async (username, password) => {
    await api.get('auth/state/', { authRequest: true })
    const res = await api.post('auth/login/', { username, password }, { authRequest: true, hideToast: true })
    return setUser(res.data)
  }

  const setup = async (payload) => {
    await api.get('auth/state/', { authRequest: true })
    const res = await api.post('auth/setup/', payload, { authRequest: true, hideToast: true })
    needsSetup.value = false
    return setUser(res.data)
  }

  const logout = async () => {
    try {
      await api.post('auth/logout/', null, { authRequest: true, hideToast: true })
    } catch {}
    user.value = null
  }

  const forget = () => { user.value = null }

  const changePassword = async (oldPassword, newPassword) => {
    const res = await api.post('auth/change-password/', { old_password: oldPassword, new_password: newPassword },
      { authRequest: true, hideToast: true })
    return setUser(res.data)
  }

  const updateMe = async (payload) => {
    const res = await api.patch('auth/me/', payload, { authRequest: true, hideToast: true })
    return setUser(res.data)
  }

  const savePreferences = (changes) => updateMe({ preferences: changes })

  const setPin = async (password, pin) => {
    const res = await api.post('auth/pin/', { password, pin }, { authRequest: true, hideToast: true })
    user.value = res.data
    return res.data
  }

  const startKiosk = async (sessionId) => {
    const res = await api.post('auth/kiosk/start/', { session: sessionId }, { hideToast: true })
    user.value = res.data
    return res.data
  }

  const exitKiosk = async (secret) => {
    const res = await api.post('auth/kiosk/exit/', { secret }, { authRequest: true, hideToast: true })
    user.value = res.data
    return res.data
  }

  const setViewAs = async (roleId) => {
    const res = await api.post('auth/view-as/', { role: roleId ?? null }, { authRequest: true })
    user.value = res.data
    return res.data
  }

  return {
    user, needsSetup, version, loaded, isLoggedIn, isAdmin, kioskSession, isSubjectOnly, subject, viewAs, realIsAdmin,
    appSettings, passwordRules, preferences, labPreferences, can, canSomewhere, onlyOwn, canOpen, offers, isHidden, refresh, ensureLoaded, login, setup, logout, forget,
    changePassword, updateMe, savePreferences, setPin, startKiosk, exitKiosk, setViewAs
  }
}
