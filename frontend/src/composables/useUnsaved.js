import { computed, effectScope, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const holders = new Set()
const question = ref(null)
let answer = null

const open = () => [...holders].filter(holder => !holder.onlyOnClose && holder.isDirty())
export const hasUnsaved = () => open().length > 0
export const wouldLoseData = () => [...holders].some(holder => holder.isDirty())
export const keepsInput = () => [...holders].some(holder => !holder.isOnlySent && holder.isDirty())

const warnOnClose = (event) => {
  if (!wouldLoseData()) return
  event.preventDefault()
  event.returnValue = ''
}

export const saveCompleteAnswers = () => Promise.allSettled([...holders].map(holder => holder.saveComplete?.()))

export function holdUnsaved (holder) {
  if (!holders.size && typeof window !== 'undefined') window.addEventListener('beforeunload', warnOnClose)
  holders.add(holder)
  return () => {
    holders.delete(holder)
    if (!holders.size && typeof window !== 'undefined') window.removeEventListener('beforeunload', warnOnClose)
  }
}

export const holdWindow = (more = {}) => holdUnsaved({ isDirty: () => true, onlyOnClose: true, ...more })

export function holdWindowWhile (isSaving) {
  let release = null
  const follow = (saving) => {
    if (saving) release ??= holdWindow()
    else release = release?.()
  }
  effectScope(true).run(() => watch(isSaving, follow, { flush: 'sync' }))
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
const thawed = (text) => JSON.parse(text ?? 'null')

const withLaterEdits = (value, now, before) => {
  if (now === null || before === null || frozen(now) === frozen(before)) return value
  if (Array.isArray(value)) return now
  const edited = Object.keys(value).filter(key => frozen(now[key]) !== frozen(before[key]))
  return { ...value, ...Object.fromEntries(edited.map(key => [key, now[key]])) }
}

export function useDraft (read, { save, apply } = {}) {
  const stored = ref(null)
  const dirty = computed(() => stored.value !== null && frozen(read()) !== stored.value)
  const keep = () => { stored.value = frozen(read()) }
  const reset = () => { if (stored.value !== null) apply?.(thawed(stored.value)) }
  const sent = () => thawed(frozen(read()))
  const receive = (value, before = thawed(stored.value)) => {
    const now = sent()
    stored.value = frozen(value)
    apply?.(withLaterEdits(value, now, before))
  }
  useUnsaved(() => dirty.value, { save, discard: apply ? reset : keep })
  return { dirty, keep, reset, sent, receive }
}
