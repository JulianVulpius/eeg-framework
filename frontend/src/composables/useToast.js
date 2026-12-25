import { ref } from 'vue'
import { toastDuration, withDefaults } from '@/utils/accounts/preferences'

const toasts = ref([])
let toastId = 0
const timers = new Map()
const preferences = ref(withDefaults())
const MAX_VISIBLE = 4
const quiet = ref(false)
const TOAST_TYPES = Object.freeze(['success', 'info', 'warning', 'error', 'deleted'])

export function setToastPreferences (value) {
  preferences.value = withDefaults(value)
}

export function setQuietToasts (value) {
  quiet.value = !!value
}

export function useToast () {
  const removeToast = (id) => {
    clearTimeout(timers.get(id))
    timers.delete(id)
    const index = toasts.value.findIndex(toast => toast.id === id)
    if (index !== -1) {
      toasts.value.splice(index, 1)
    }
  }

  const schedule = (toast, ms = toast.duration) => {
    clearTimeout(timers.get(toast.id))
    toast.endsAt = Date.now() + ms
    toast.remaining = ms
    toast.paused = false
    toast.round = (toast.round || 0) + 1
    timers.set(toast.id, setTimeout(() => removeToast(toast.id), ms))
  }

  const pauseToast = (id) => {
    const toast = toasts.value.find(entry => entry.id === id)
    if (!toast || toast.paused) return
    clearTimeout(timers.get(id))
    toast.remaining = Math.max(400, toast.endsAt - Date.now())
    toast.paused = true
  }

  const resumeToast = (id) => {
    const toast = toasts.value.find(entry => entry.id === id)
    if (!toast || !toast.paused) return
    toast.paused = false
    toast.endsAt = Date.now() + toast.remaining
    timers.set(id, setTimeout(() => removeToast(id), toast.remaining))
  }

  const showToast = (message, type = 'success') => {
    if (quiet.value && type === 'success') return
    const kind = TOAST_TYPES.includes(type) ? type : 'info'
    const existing = toasts.value.find(entry => entry.message === message && entry.type === kind)
    if (existing) {
      existing.count = (existing.count || 1) + 1
      schedule(existing)
      return
    }
    const toast = { id: toastId++, message, type: kind, count: 1, duration: toastDuration(preferences.value, kind) }
    toasts.value.push(toast)
    while (toasts.value.length > MAX_VISIBLE) removeToast(toasts.value[0].id)
    schedule(toasts.value[toasts.value.length - 1])
  }

  return { toasts, preferences, showToast, removeToast, pauseToast, resumeToast }
}
