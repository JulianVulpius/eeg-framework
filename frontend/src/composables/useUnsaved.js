import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const holders = new Set()
const question = ref(null)
let answer = null

const open = () => [...holders].filter(holder => holder.isDirty())
export const hasUnsaved = () => open().length > 0

const warnOnClose = (event) => {
  if (!hasUnsaved()) return
  event.preventDefault()
  event.returnValue = ''
}

export function holdUnsaved (holder) {
  if (!holders.size && typeof window !== 'undefined') window.addEventListener('beforeunload', warnOnClose)
  holders.add(holder)
  return () => {
    holders.delete(holder)
    if (!holders.size && typeof window !== 'undefined') window.removeEventListener('beforeunload', warnOnClose)
  }
}

export function askBeforeLeaving () {
  const dirty = open()
  if (!dirty.length) return Promise.resolve(true)
  answer?.(false)
  return new Promise(resolve => {
    answer = resolve
    question.value = { canSave: dirty.every(holder => holder.save), text: dirty.find(holder => holder.text)?.text || '' }
  })
}

const settle = (value) => {
  question.value = null
  const resolve = answer
  answer = null
  resolve?.(value)
}

export function useLeaveQuestion () {
  const busy = ref(false)
  return {
    question,
    busy,
    stay: () => settle(false),
    discard: () => {
      open().forEach(holder => holder.discard?.())
      settle(true)
    },
    save: async () => {
      busy.value = true
      try {
        for (const holder of open()) await holder.save()
        settle(!hasUnsaved())
      } catch {
        settle(false)
      } finally {
        busy.value = false
      }
    }
  }
}

export function useUnsaved (isDirty, options = {}) {
  let release = null
  onMounted(() => { release = holdUnsaved({ isDirty: () => !!isDirty(), ...options }) })
  onBeforeUnmount(() => release?.())
}

const frozen = (value) => JSON.stringify(value ?? null)

export function useDraft (read, { save, apply } = {}) {
  const stored = ref(null)
  const dirty = computed(() => stored.value !== null && frozen(read()) !== stored.value)
  const keep = () => { stored.value = frozen(read()) }
  const reset = () => { if (stored.value !== null) apply?.(JSON.parse(stored.value)) }
  useUnsaved(() => dirty.value, { save, discard: apply ? reset : keep })
  return { dirty, keep, reset }
}
