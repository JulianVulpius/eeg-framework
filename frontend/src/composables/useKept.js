import { watch } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from '@/composables/useAuth'

const memory = new Map()

export function useKept (read, apply) {
  const place = `${useAuth().user.value?.id ?? ''}|${useRoute()?.path || ''}`
  const kept = memory.get(place)
  if (kept) apply(kept)
  watch(read, (value) => { memory.set(place, value) }, { deep: true })
}
