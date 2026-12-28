import { onMounted, onUnmounted, ref } from 'vue'

export function useDropdown () {
  const open = ref(false)
  const root = ref(null)
  const closeOutside = (event) => { if (root.value && !root.value.contains(event.target)) open.value = false }
  const closeOnEscape = (event) => {
    if (event.key !== 'Escape' || !open.value) return
    open.value = false
    root.value?.querySelector('button')?.focus()
  }

  onMounted(() => {
    document.addEventListener('click', closeOutside)
    document.addEventListener('keydown', closeOnEscape)
  })
  onUnmounted(() => {
    document.removeEventListener('click', closeOutside)
    document.removeEventListener('keydown', closeOnEscape)
  })
  return { open, root }
}
