import { onMounted, onUnmounted, ref } from 'vue'

export function useDropdown () {
  const open = ref(false)
  const root = ref(null)
  const closeOutside = (event) => { if (root.value && !root.value.contains(event.target)) open.value = false }

  onMounted(() => document.addEventListener('click', closeOutside))
  onUnmounted(() => document.removeEventListener('click', closeOutside))
  return { open, root }
}
