import { onUnmounted, ref } from 'vue'

export function useRunClock () {
  const seconds = ref(0)
  let startedAt = 0
  let interval = null

  const hold = () => clearInterval(interval)
  const go = () => {
    hold()
    interval = setInterval(() => { seconds.value++ }, 1000)
  }
  const begin = () => {
    seconds.value = 0
    startedAt = performance.now()
    go()
  }
  const reset = () => {
    seconds.value = 0
    startedAt = 0
  }
  const secondsSinceStart = (now) => (startedAt ? (now - startedAt) / 1000 : null)
  onUnmounted(hold)

  return { seconds, begin, go, hold, reset, secondsSinceStart }
}
