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

  const onKeydown = (event) => {
    const count = entries.value.length
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      if (!isOpen.value) {
        open()
        active.value = count ? 0 : -1
      } else if (count) {
        const step = event.key === 'ArrowDown' ? 1 : -1
        const from = active.value < 0 && step < 0 ? 0 : active.value
        active.value = (from + step + count) % count
      }
      reveal()
    } else if (event.key === 'Enter') {
      if (isOpen.value && active.value >= 0 && active.value < count) {
        event.preventDefault()
        choose(entries.value[active.value])
        active.value = -1
      }
    } else if (event.key === 'Escape') {
      if (isOpen.value) {
        event.preventDefault()
        event.stopPropagation()
        close()
        active.value = -1
      }
    } else if (event.key === 'Tab' && isOpen.value) {
      close()
      active.value = -1
    }
  }

  const activeDescendant = computed(() => (isOpen.value && active.value >= 0 ? optionId(active.value) : null))

  return { listId, active, optionId, onKeydown, activeDescendant }
}
