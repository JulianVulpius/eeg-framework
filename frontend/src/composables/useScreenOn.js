import { watch } from 'vue'
import { needsScreen } from '@/composables/useIdleLogout'

const keepOn = ({ document: page, navigator }) => {
  let over = false
  let lock = null
  const ask = async () => {
    if (page.visibilityState !== 'visible') return
    const fresh = await navigator.wakeLock?.request('screen').catch(() => null)
    lock?.release()
    lock = fresh
    if (over) lock?.release()
  }
  const stop = () => {
    over = true
    page.removeEventListener('visibilitychange', ask)
    window.removeEventListener('pagehide', stop)
    lock?.release()
  }
  page.addEventListener('visibilitychange', ask)
  window.addEventListener('pagehide', stop)
  ask()
  return stop
}

export const useScreenOn = (windowOf = () => window) => watch([windowOf, needsScreen], ([shown, needed], _before, onCleanup) => {
  if (shown && needed) onCleanup(keepOn(shown))
}, { immediate: true })
