import { computed, ref } from 'vue'

export function useSaveQueue (onError) {
  const waiting = ref(0)
  let last = Promise.resolve()

  const enqueue = (work) => {
    waiting.value++
    const result = last.then(async () => {
      try {
        await work()
        return true
      } catch (error) {
        await onError(error)
        return false
      } finally {
        waiting.value--
      }
    })
    last = result
    return result
  }

  return { enqueue, busy: computed(() => waiting.value > 0) }
}
