import { computed, ref } from 'vue'
import { canOpenMedia } from '@/utils/files/media'

const MEDIA_TYPES = ['IMAGE', 'VIDEO', 'AUDIO']

const mediaIn = (items) => [...new Map(items.filter(item => MEDIA_TYPES.includes(item.type)).map(item => [item.id, item])).values()]

export function useMediaPreload (items) {
  const isDone = ref(false)
  const total = ref(0)
  const loaded = ref(0)
  const failed = ref([])
  let round = 0

  const startRound = (count) => {
    round += 1
    total.value = count
    loaded.value = 0
    failed.value = []
    return round
  }
  const clear = () => {
    startRound(0)
    isDone.value = false
  }

  const load = () => {
    const files = mediaIn(items.value)
    const own = startRound(files.length)
    isDone.value = !files.length
    files.forEach(async item => {
      const works = !!item.file && await canOpenMedia(item.file, item.type)
      if (own !== round) return
      if (works) loaded.value++
      else failed.value.push(item)
      isDone.value = loaded.value + failed.value.length === files.length
    })
  }

  return { isDone, total, loaded, failed, failedNames: computed(() => failed.value.map(item => item.name).join(', ')), clear, load }
}
