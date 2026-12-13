import { onMounted, onUnmounted, reactive } from 'vue'

const locks = reactive(new Set())

export const holdAwake = (key) => { locks.add(key) }
export const releaseAwake = (key) => { locks.delete(key) }
export const isHeldAwake = () => locks.size > 0

const EVENTS = ['mousemove', 'mousedown', 'keydown', 'wheel', 'touchstart', 'scroll']

export function useIdleLogout({ minutes = 30, onIdle, isEnabled = () => true }) {
  const limit = () => {
    const value = Number(typeof minutes === 'function' ? minutes() : minutes)
    return Number.isFinite(value) && value > 0 ? value : 30
  }
  let last = Date.now()
  let timer = null
  const touch = () => { last = Date.now() }

  const check = () => {
    if (!isEnabled() || isHeldAwake()) {
      touch()
      return
    }
    if (Date.now() - last >= limit() * 60 * 1000) {
      touch()
      onIdle()
    }
  }

  onMounted(() => {
    EVENTS.forEach(e => window.addEventListener(e, touch, { passive: true }))
    timer = setInterval(check, 20 * 1000)
  })
  onUnmounted(() => {
    EVENTS.forEach(e => window.removeEventListener(e, touch))
    clearInterval(timer)
  })

  return { touch, check }
}
