import { useFormatters } from '@/composables/useFormatters'
import { MAX_MEDIA_BYTES } from '@/utils/addons/addons'
import { asDataUrl } from '@/utils/files/files'

export function useAddonMedia () {
  const { getAbsoluteUrl } = useFormatters()

  const loadAddonMedia = async (files) => {
    const media = []
    const skipped = []
    let total = 0
    for (const file of files || []) {
      const type = { AUDIO: 'audio', IMAGE: 'image' }[file.media_type]
      if (!type || !file.url) { skipped.push(file.name || '?'); continue }
      try {
        const response = await fetch(getAbsoluteUrl(file.url), { credentials: 'include' })
        if (!response.ok) throw new Error(String(response.status))
        const blob = await response.blob()
        if (total + blob.size > MAX_MEDIA_BYTES) { skipped.push(file.name); continue }
        total += blob.size
        media.push({ name: file.name || '', type, url: await asDataUrl(blob) })
      } catch {
        skipped.push(file.name || '?')
      }
    }
    return { media, skipped }
  }

  return { loadAddonMedia }
}
