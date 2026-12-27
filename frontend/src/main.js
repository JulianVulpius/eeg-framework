import '@fontsource-variable/inter'
import './assets/styles/main.css'

import { createApp } from 'vue'

import App from './App.vue'
import router from './router'

import i18n, { chosenLanguage, loadLocaleMessages } from './i18n'
import { defaultLanguage, languageOfBrowser } from './config/languageConfig'
import { initTheme } from './composables/useTheme'
import api, { setAuthHandlers } from './services/api'
import { useAuth } from './composables/useAuth'
import { useGlobalModal } from './composables/useGlobalModal'
import { keepsInput } from './composables/useUnsaved'
import { followOtherTabs } from './composables/useOtherTabs'
import { watchLabels } from './utils/ui/a11yLabels'
import { createReporter, watchErrors } from './utils/system/errorReport'

initTheme()

const app = createApp(App)

const auth = useAuth()
const staysBecauseOfInput = (key) => {
  if (!keepsInput()) return false
  useGlobalModal().showWarning(i18n.global.t(key), i18n.global.t('common.warning'))
  return true
}
const toLogin = () => {
  if (staysBecauseOfInput('auth.signed_out_unsaved')) return
  auth.forget()
  const current = router.currentRoute.value
  if (current.name !== 'login') router.push({ name: 'login', query: { next: current.fullPath, expired: '1' } })
}
setAuthHandlers({
  onUnauthenticated: toLogin,
  onSecondFactor: () => auth.refresh().then(() => router.push({ name: 'two-factor' })),
  onInvitationEnded: () => staysBecauseOfInput('invitation.ended_unsaved') || auth.refresh().then(() => router.push({ name: 'join' })),
  onPasswordChange: () => auth.refresh().then(() => router.push({ name: 'change-password' })),
  onKiosk: async () => {
    await auth.refresh()
    if (router.currentRoute.value.path === '/sessions/runner') {
      const { showWarning } = useGlobalModal()
      showWarning(i18n.global.t('kiosk.blocked'), i18n.global.t('common.warning'))
    } else {
      router.push('/')
    }
  }
})

followOtherTabs(auth, { toLogin, toStart: () => router.push('/') })

const reportClientError = createReporter((report) =>
  api.post('client-errors/', report, { hideToast: true, silentErrors: true }))
watchErrors(app, window, (error, source, info) => {
  if (reportClientError(error, source, info, window.location.pathname)) {
    useGlobalModal().showWarning(i18n.global.t('errors.unexpected'), i18n.global.t('common.error'))
  }
})

app.use(router)
app.use(i18n)

const chosen = chosenLanguage()
const initialLocale = chosen || languageOfBrowser(navigator.languages?.length ? navigator.languages : [navigator.language]) || defaultLanguage

const mount = () => {
  app.mount('#app')
  watchLabels()
}

loadLocaleMessages(initialLocale, !!chosen).then(mount).catch(error => {
  console.error("Kritischer Fehler beim Laden der Initialsprache:", error)
  mount()
})
