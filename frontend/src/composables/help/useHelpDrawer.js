import { ref } from 'vue'

const open = ref(false)
const anchor = ref('')

export function openHelp (chapter = '') {
  if (chapter) anchor.value = chapter
  open.value = true
}

export function closeHelp () {
  open.value = false
}

export function toggleHelp (chapter = '') {
  if (open.value && (!chapter || chapter === anchor.value)) closeHelp()
  else openHelp(chapter)
}

export function useHelpDrawer () {
  return { open, anchor, openHelp, closeHelp, toggleHelp }
}
