import { onMounted, onUnmounted } from 'vue'

const FIELDS = ['INPUT', 'TEXTAREA', 'SELECT']
const isTyping = (target) => FIELDS.includes(target?.tagName) || target?.isContentEditable

export function useFreeKeys ({ keys, isActive, send }) {
  const press = (event) => {
    if (!isActive() || isTyping(event.target) || event.repeat) return
    const found = keys.value.find(key => key.key_code.toLowerCase() === event.key.toLowerCase())
    if (!found) return
    event.preventDefault()
    send(found.triggerChar, `Manual: ${found.triggerName}`)
  }
  onMounted(() => window.addEventListener('keydown', press))
  onUnmounted(() => window.removeEventListener('keydown', press))

  return { press }
}
