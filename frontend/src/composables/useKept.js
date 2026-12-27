import { watch } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from '@/composables/useAuth'

const memory = new Map()

export function useKept (read, apply, part = '') {
  const place = `${useAuth().user.value?.id ?? ''}|${useRoute()?.path || ''}|${part}`
  const kept = memory.get(place)
  if (kept) apply(kept)
  watch(read, (value) => { memory.set(place, value) }, { deep: true })
}
