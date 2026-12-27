import { fixedNumber } from '@/utils/numberText'
import { isGiven } from '@/utils/values'

export function formatBytes(bytes) {
  if (!isGiven(bytes)) return '-'
  const n = Number(bytes)
  if (!Number.isFinite(n) || n < 0) return '-'
  if (n < 1024) return `${n} B`
  if (n < 1024 ** 2) return `${Math.round(n / 1024)} KB`
  if (n < 1024 ** 3) return `${fixedNumber(n / 1024 ** 2, 1)} MB`
  return `${fixedNumber(n / 1024 ** 3, 2)} GB`
}

const MAX_STEM_CHARS = 60
export const fileStem = (name) => name.replace(/[^\p{L}\p{N}_-]+/gu, '_').slice(0, MAX_STEM_CHARS)

export function downloadBlob(blob, fileName) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = fileName
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}

export const downloadText = (text, fileName, type) => downloadBlob(new Blob([text], { type: `${type};charset=utf-8` }), fileName)

export function fileNameOf(response, fallback) {
  const header = String(response?.headers?.['content-disposition'] || '')
  const coded = header.match(/filename\*=utf-8''([^;]+)/i)
  if (coded) {
    try { return decodeURIComponent(coded[1]) } catch {}
  }
  return header.match(/filename="([^"]+)"/)?.[1] || fallback
}

export const asDataUrl = (blob) => new Promise((resolve, reject) => {
  const reader = new FileReader()
  reader.onload = () => resolve(reader.result)
  reader.onerror = () => reject(reader.error)
  reader.readAsDataURL(blob)
})
