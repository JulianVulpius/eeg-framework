import { onMounted, onUnmounted, reactive } from 'vue'

const locks = reactive(new Map())

export const holdAwake = (key, { screen = true } = {}) => { locks.set(key, screen) }
export const releaseAwake = (key) => { locks.delete(key) }
export const isHeldAwake = () => locks.size > 0
export const needsScreen = () => [...locks.values()].includes(true)

const EVENTS = ['mousemove', 'mousedown', 'keydown', 'wheel', 'touchstart', 'scroll']
const LAST_USE = 'eeg-last-use'
const SHARE_MS = 5000
const SOON_MS = 60 * 1000

const share = (time) => { try { localStorage.setItem(LAST_USE, String(time)) } catch {} }
const lastUseInAnyTab = (here) => {
  try {
    const shared = Number(localStorage.getItem(LAST_USE)) || 0
    return shared <= Date.now() ? Math.max(here, shared) : here
  } catch { return here }
}

export function useIdleLogout({ minutes = 30, onSoon = () => {}, onIdle, isEnabled = () => true }) {
  const limit = () => {
    const value = Number(typeof minutes === 'function' ? minutes() : minutes)
    return Number.isFinite(value) && value > 0 ? value : 30
  }
  let last = Date.now()
  let shared = 0
  let timer = null
  const touch = () => {
    last = Date.now()
    if (Math.abs(last - shared) < SHARE_MS) return
    shared = last
    share(last)
  }

  const check = () => {
    if (!isEnabled() || isHeldAwake()) {
      touch()
      return
    }
    const left = lastUseInAnyTab(last) + limit() * 60 * 1000 - Date.now()
    if (left <= 0) {
      last = Date.now()
      onIdle()
    } else if (left <= SOON_MS) onSoon()
  }

  onMounted(() => {
    EVENTS.forEach(name => window.addEventListener(name, touch, { passive: true }))
    timer = setInterval(check, 20 * 1000)
  })
  onUnmounted(() => {
    EVENTS.forEach(name => window.removeEventListener(name, touch))
    clearInterval(timer)
  })
}
