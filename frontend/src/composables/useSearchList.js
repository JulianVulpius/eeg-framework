import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useComboboxKeys } from '@/composables/useComboboxKeys'

export function useSearchList ({
  labelOf, chosen, options, required = () => false, disabled = () => false, choose, extra = () => [],
  filled = () => !!chosen()
}) {
  const isOpen = ref(false)
  const searchQuery = ref('')
  const nameOfChosen = () => { const entry = chosen(); return entry ? labelOf(entry) : '' }
  const showChosen = () => { searchQuery.value = nameOfChosen() }

  const open = (text = '') => {
    if (disabled()) return
    isOpen.value = true
    searchQuery.value = text
  }
  const close = () => {
    if (!isOpen.value) return
    isOpen.value = false
    showChosen()
  }
  const onFocus = () => { if (!filled()) open() }
  const onClick = () => { if (!isOpen.value) open() }
  const onInput = (event) => { if (!isOpen.value) open(event.data ?? '') }
  const onFocusout = (event) => { if (!event.currentTarget.contains(event.relatedTarget)) close() }

  const matches = computed(() => options(searchQuery.value.trim().toLowerCase()))
  const entries = computed(() => [...(required() ? [] : [null]), ...matches.value, ...extra(searchQuery.value.trim(), matches.value)])
  const select = (entry) => {
    isOpen.value = false
    choose(entry)
    searchQuery.value = entry ? labelOf(entry) : ''
  }

  const keys = useComboboxKeys({ entries, isOpen, open: () => open(), close, choose: select })
  watch(searchQuery, (query) => {
    if (!isOpen.value) return
    const first = required() ? 0 : 1
    keys.active.value = query && entries.value.some(Boolean) ? first : -1
  })
  watch(nameOfChosen, () => { if (!isOpen.value) showChosen() }, { immediate: true })

  onMounted(() => document.addEventListener('click', close))
  onUnmounted(() => document.removeEventListener('click', close))

  return { isOpen, searchQuery, entries, select, onFocus, onClick, onInput, onFocusout, ...keys }
}
