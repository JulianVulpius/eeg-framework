const files = import.meta.glob('../../../../docs/images/*/*.png', { eager: true, query: '?url', import: 'default' })
const byName = Object.fromEntries(Object.entries(files).map(([file, url]) => [file.split('/images/')[1], url]))

export const docImage = (name) => byName[name] || ''

const asDataUrl = async (blob) => {
  const bytes = new Uint8Array(await blob.arrayBuffer())
  let binary = ''
  for (let start = 0; start < bytes.length; start += 0x8000) binary += String.fromCharCode(...bytes.subarray(start, start + 0x8000))
  return `data:${blob.type || 'image/png'};base64,${btoa(binary)}`
}

export async function inlineImages (html, load = (url) => fetch(url).then(response => response.blob())) {
  const urls = [...new Set([...String(html).matchAll(/<img\b[^>]*\bsrc="([^"]+)"/g)].map(match => match[1]))]
  let result = String(html)
  for (const url of urls.filter(url => !url.startsWith('data:'))) {
    try {
      const data = await asDataUrl(await load(url))
      result = result.split(`src="${url}"`).join(`src="${data}"`)
    } catch {
    }
  }
  return result
}
