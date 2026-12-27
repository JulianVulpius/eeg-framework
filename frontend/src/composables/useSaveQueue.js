import { computed, ref } from 'vue'
import { holdWindow } from '@/composables/useUnsaved'

export function useSaveQueue (onError) {
  const waiting = ref(0)
  let last = Promise.resolve()

  const enqueue = (work) => {
    waiting.value++
    const release = holdWindow({ isOnlySent: true })
    const result = last.then(async () => {
      try {
        await work()
        return true
      } catch (error) {
        await onError(error)
        return false
      } finally {
        waiting.value--
        release()
      }
    })
    last = result
    return result
  }

  return { enqueue, busy: computed(() => waiting.value > 0) }
}
