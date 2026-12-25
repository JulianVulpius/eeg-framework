import { computed, nextTick, ref } from 'vue'

let counter = 0

export function useComboboxKeys({ entries, isOpen, open, close, choose }) {
  const listId = `combobox-${++counter}`
  const active = ref(-1)
  const optionId = (index) => `${listId}-option-${index}`

  const reveal = async () => {
    await nextTick()
    const element = typeof document !== 'undefined' ? document.getElementById(optionId(active.value)) : null
    element?.scrollIntoView?.({ block: 'nearest' })
  }

  const move = (event, step) => {
    const count = entries.value.length
    event.preventDefault()
    if (!isOpen.value) {
      open()
      active.value = count ? 0 : -1
    } else if (count) {
      const from = active.value < 0 && step < 0 ? 0 : active.value
      active.value = (from + step + count) % count
    }
    reveal()
  }
  const leave = () => {
    close()
    active.value = -1
  }
  const KEYS = {
    ArrowDown: (event) => move(event, 1),
    ArrowUp: (event) => move(event, -1),
    Enter (event) {
      if (!isOpen.value || active.value < 0 || active.value >= entries.value.length) return
      event.preventDefault()
      choose(entries.value[active.value])
      active.value = -1
    },
    Escape (event) {
      if (!isOpen.value) return
      event.preventDefault()
      event.stopPropagation()
      leave()
    },
    Tab () { if (isOpen.value) leave() }
  }
  const onKeydown = (event) => KEYS[event.key]?.(event)

  const activeDescendant = computed(() => (isOpen.value && active.value >= 0 ? optionId(active.value) : null))

  return { listId, active, optionId, onKeydown, activeDescendant }
}
