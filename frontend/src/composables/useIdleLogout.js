import { onMounted, onUnmounted, reactive } from 'vue'

const locks = reactive(new Set())

export const holdAwake = (key) => { locks.add(key) }
export const releaseAwake = (key) => { locks.delete(key) }
export const isHeldAwake = () => locks.size > 0

const EVENTS = ['mousemove', 'mousedown', 'keydown', 'wheel', 'touchstart', 'scroll']
const LAST_USE = 'eeg-last-use'
const SHARE_MS = 5000

const share = (time) => { try { localStorage.setItem(LAST_USE, String(time)) } catch {} }
const lastUseInAnyTab = (here) => {
  try {
    const shared = Number(localStorage.getItem(LAST_USE)) || 0
    return shared <= Date.now() ? Math.max(here, shared) : here
  } catch { return here }
}

export function useIdleLogout({ minutes = 30, onIdle, isEnabled = () => true }) {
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
    if (Date.now() - lastUseInAnyTab(last) >= limit() * 60 * 1000) {
      last = Date.now()
      onIdle()
    }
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
