import { onMounted, onUnmounted, ref } from 'vue'

export function useFullscreen (element, onError) {
  const isFullscreen = ref(false)
  const note = () => { isFullscreen.value = !!document.fullscreenElement }
  const leave = () => { if (document.fullscreenElement) document.exitFullscreen() }
  const toggle = () => {
    if (document.fullscreenElement) document.exitFullscreen()
    else element.value?.requestFullscreen().catch(onError)
  }
  onMounted(() => document.addEventListener('fullscreenchange', note))
  onUnmounted(() => document.removeEventListener('fullscreenchange', note))

  return { isFullscreen, toggle, leave }
}
