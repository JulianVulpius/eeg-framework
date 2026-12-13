import { useFormatters } from '@/composables/useFormatters'
import { MAX_MEDIA_BYTES } from '@/utils/addons'

const readAsDataUrl = (blob) => new Promise((resolve, reject) => {
  const reader = new FileReader()
  reader.onload = () => resolve(reader.result)
  reader.onerror = () => reject(reader.error)
  reader.readAsDataURL(blob)
})

export function useAddonMedia () {
  const { getAbsoluteUrl } = useFormatters()

  const loadAddonMedia = async (files) => {
    const media = []
    const skipped = []
    let total = 0
    for (const file of files || []) {
      const type = file.media_type === 'AUDIO' ? 'audio' : (file.media_type === 'IMAGE' ? 'image' : null)
      if (!type || !file.url) { skipped.push(file.name || '?'); continue }
      try {
        const response = await fetch(getAbsoluteUrl(file.url), { credentials: 'include' })
        if (!response.ok) throw new Error(String(response.status))
        const blob = await response.blob()
        if (total + blob.size > MAX_MEDIA_BYTES) { skipped.push(file.name); continue }
        total += blob.size
        media.push({ name: file.name || '', type, url: await readAsDataUrl(blob) })
      } catch {
        skipped.push(file.name || '?')
      }
    }
    return { media, skipped }
  }

  return { loadAddonMedia }
}
