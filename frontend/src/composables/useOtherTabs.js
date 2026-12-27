import { isHeldAwake } from '@/composables/useIdleLogout'
import { hasUnsaved } from '@/composables/useUnsaved'

const KEY = 'eeg-session-changed'

export const tellOtherTabs = () => { try { localStorage.setItem(KEY, String(Date.now())) } catch {} }

export function followOtherTabs (auth, { toLogin, toStart }) {
  const isBusy = () => hasUnsaved() || (isHeldAwake() && !auth.kioskSession.value)
  window.addEventListener('storage', async (event) => {
    if (event.key !== KEY || !auth.isLoggedIn.value || isBusy()) return
    const before = auth.user.value.id
    await auth.refresh().catch(() => {})
    if (!auth.isLoggedIn.value) toLogin()
    else if (auth.kioskSession.value || auth.user.value.id !== before) toStart()
  })
}
