import { computed, ref } from 'vue'
import api from '@/services/api'
import { tellOtherTabs } from '@/composables/useOtherTabs'
import { languageOfInstallation } from '@/config/languageConfig'
import { chosenLanguage, loadLocaleMessages } from '@/i18n'
import { LEVEL_RANK, anyAreasForPath, areaForPath, grantAllows, roleLevel } from '@/utils/accounts/permissions'
import { withDefaults } from '@/utils/accounts/preferences'
import { routeHidden } from '@/utils/accounts/modules'

const user = ref(null)
const needsSetup = ref(false)
const version = ref('')
const QUIET = { authRequest: true, hideToast: true }
const DEFAULT_APP_SETTINGS = Object.freeze({ categories_required: false, idle_logout_minutes: 30, hidden_modules: [] })
const loaded = ref(false)
let loading = null
const publicPasswordRules = ref(null)
const publicLabPreferences = ref(null)
const codeNeeded = ref(false)
const participantsOnly = ref(false)
const hasInvitations = ref(false)
const sso = ref(null)
const switchingKiosk = ref(false)

const setUser = async (data) => {
  user.value = data
  if (data) codeNeeded.value = false
  if (data?.language && !data.invited) await loadLocaleMessages(data.language)
  return data
}
const signedIn = (response) => {
  tellOtherTabs()
  return setUser(response.data)
}

export function useAuth() {
  const isLoggedIn = computed(() => !!user.value)
  const isAdmin = computed(() => !!user.value?.is_admin)
  const kioskSession = computed(() => user.value?.kiosk_session ?? null)
  const isSubjectOnly = computed(() => !!user.value?.subject_only)
  const isInvited = computed(() => !!user.value?.invited)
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
    can(area, level) || (user.value?.study_grants || []).some(grant => LEVEL_RANK[roleLevel(grant.levels, area)] >= LEVEL_RANK[level])

  const onlyOwn = (area) => !user.value?.is_admin && (user.value?.own || []).includes(area)
  const onlyOwnStudies = (area) => !user.value?.is_admin && (user.value?.own_studies || []).includes(area)

  const canOpen = (path) => {
    const any = anyAreasForPath(path)
    if (any) return any.areas.some(area => canSomewhere(area, any.level))
    return can(areaForPath(path), 'view')
  }

  const isHidden = (path) => routeHidden(path, appSettings.value.hidden_modules)
  const offers = (path) => canOpen(path) && !isHidden(path)

  const refresh = async () => {
    const response = await api.get('auth/state/', { authRequest: true })
    needsSetup.value = response.data.needs_setup
    version.value = response.data.version || ''
    codeNeeded.value = !!response.data.code_needed
    participantsOnly.value = !!response.data.participants_only
    hasInvitations.value = !!response.data.invitations
    sso.value = response.data.sso || null
    if (response.data.password_rules) publicPasswordRules.value = response.data.password_rules
    if (response.data.lab_preferences) publicLabPreferences.value = response.data.lab_preferences
    const installed = languageOfInstallation(response.data, chosenLanguage())
    if (installed) await loadLocaleMessages(installed, false)
    await setUser(response.data.user)
    loaded.value = true
    return response.data
  }

  const ensureLoaded = () => {
    if (loaded.value) return Promise.resolve()
    if (!loading) loading = refresh().catch(() => { loaded.value = true }).finally(() => { loading = null })
    return loading
  }

  const login = async (username, password) => {
    await api.get('auth/state/', { authRequest: true })
    const response = await api.post('auth/login/', { username, password }, QUIET)
    if (response.data.code_needed) {
      codeNeeded.value = true
      return null
    }
    return signedIn(response)
  }

  const sendCode = async (code) => {
    const response = await api.post('auth/login/code/', { code }, QUIET)
    return signedIn(response)
  }

  const cancelCode = async () => {
    codeNeeded.value = false
    await api.delete('auth/login/code/', QUIET).catch(() => {})
  }

  const join = async (code) => {
    await api.get('auth/state/', { authRequest: true })
    const response = await api.post('auth/join/', { code }, QUIET)
    if (response.data.enrolment) return response.data
    return signedIn(response)
  }

  const twoFactor = async (action, payload = {}) => {
    const response = await api.post('auth/two-factor/', { action, ...payload }, QUIET)
    if (response.data.user) user.value = response.data.user
    return response.data
  }

  const setup = async (payload) => {
    await api.get('auth/state/', { authRequest: true })
    const response = await api.post('auth/setup/', payload, QUIET)
    needsSetup.value = false
    return setUser(response.data)
  }

  const logout = async () => {
    try {
      await api.post('auth/logout/', null, { ...QUIET, isLogout: true })
      tellOtherTabs()
    } catch {}
    user.value = null
  }

  const forget = () => { user.value = null }

  const changePassword = async (oldPassword, newPassword) => {
    const response = await api.post('auth/change-password/', { old_password: oldPassword, new_password: newPassword }, QUIET)
    return setUser(response.data)
  }

  const updateMe = async (payload) => {
    const response = await api.patch('auth/me/', payload, QUIET)
    return setUser(response.data)
  }

  const savePreferences = (changes) => updateMe({ preferences: changes })

  const setPin = async (password, pin) => {
    const response = await api.post('auth/pin/', { password, pin }, QUIET)
    user.value = response.data
    return response.data
  }

  const switchKiosk = async (request, move) => {
    const response = await request
    tellOtherTabs()
    switchingKiosk.value = true
    try {
      await move?.()
    } finally {
      switchingKiosk.value = false
      user.value = response.data
    }
    return response.data
  }
  const startKiosk = (sessionId, scope, move) => switchKiosk(api.post('auth/kiosk/start/', { session: sessionId, scope }, { hideToast: true }), move)
  const exitKiosk = (secret, move) => switchKiosk(api.post('auth/kiosk/exit/', { secret }, QUIET), move)

  const setViewAs = async (roleId) => {
    const response = await api.post('auth/view-as/', { role: roleId ?? null }, { authRequest: true })
    user.value = response.data
    return response.data
  }

  return {
    user,
    needsSetup,
    version,
    loaded,
    switchingKiosk,
    codeNeeded,
    participantsOnly,
    hasInvitations,
    sso,
    sendCode,
    cancelCode,
    join,
    twoFactor,
    isLoggedIn,
    isAdmin,
    kioskSession,
    isSubjectOnly,
    isInvited,
    subject,
    viewAs,
    realIsAdmin,
    appSettings,
    passwordRules,
    preferences,
    labPreferences,
    can,
    canSomewhere,
    onlyOwn,
    onlyOwnStudies,
    canOpen,
    offers,
    isHidden,
    refresh,
    ensureLoaded,
    login,
    setup,
    logout,
    forget,
    changePassword,
    updateMe,
    savePreferences,
    setPin,
    startKiosk,
    exitKiosk,
    setViewAs
  }
}
