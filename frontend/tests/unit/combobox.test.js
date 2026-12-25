import { describe, expect, it } from 'vitest'
import { computed, ref } from 'vue'
import { useComboboxKeys } from '@/composables/useComboboxKeys'

const key = (name) => {
  const event = { key: name, defaultPrevented: false, stopped: false }
  event.preventDefault = () => { event.defaultPrevented = true }
  event.stopPropagation = () => { event.stopped = true }
  return event
}

describe('combobox keyboard', () => {
  const setup = () => {
    const isOpen = ref(false)
    const options = ref([null, { id: 1, name: 'A' }, { id: 2, name: 'B' }])
    const chosen = []
    const combo = useComboboxKeys({
      entries: computed(() => options.value),
      isOpen,
      open: () => { isOpen.value = true },
      close: () => { isOpen.value = false },
      choose: (entry) => { chosen.push(entry); isOpen.value = false }
    })
    return { isOpen, chosen, combo }
  }

  it('opens with the arrow keys, moves round and picks with Enter', () => {
    const { isOpen, chosen, combo } = setup()
    const down = key('ArrowDown')
    combo.onKeydown(down)
    expect(isOpen.value).toBe(true)
    expect(down.defaultPrevented).toBe(true)
    expect(combo.active.value).toBe(0)
    combo.onKeydown(key('ArrowDown'))
    combo.onKeydown(key('ArrowDown'))
    combo.onKeydown(key('ArrowDown'))
    expect(combo.active.value).toBe(0)
    combo.onKeydown(key('ArrowUp'))
    expect(combo.active.value).toBe(2)
    expect(combo.activeDescendant.value).toBe(combo.optionId(2))
    const enter = key('Enter')
    combo.onKeydown(enter)
    expect(enter.defaultPrevented).toBe(true)
    expect(chosen).toEqual([{ id: 2, name: 'B' }])
    expect(combo.activeDescendant.value).toBeNull()
  })

  it('picks the empty first entry with Enter too, and does nothing without a marked entry', () => {
    const { isOpen, chosen, combo } = setup()
    combo.onKeydown(key('ArrowDown'))
    combo.onKeydown(key('Enter'))
    expect(chosen).toEqual([null])
    isOpen.value = true
    combo.onKeydown(key('Enter'))
    expect(chosen).toEqual([null])
  })

  it('closes with Escape without closing the dialog around it', () => {
    const { isOpen, combo } = setup()
    combo.onKeydown(key('ArrowDown'))
    const escape = key('Escape')
    combo.onKeydown(escape)
    expect(isOpen.value).toBe(false)
    expect(escape.stopped).toBe(true)
    const enter = key('Enter')
    combo.onKeydown(enter)
    expect(enter.defaultPrevented).toBe(false)
  })
})
