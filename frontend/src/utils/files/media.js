const MEDIA_TYPES = { image: 'IMAGE', audio: 'AUDIO', video: 'VIDEO' }

export const mediaTypeOf = (file) => MEDIA_TYPES[file.type.split('/')[0]] || ''

export function readMediaDuration(source, type = 'AUDIO', timeoutMs = 15000) {
  return new Promise(resolve => {
    const isFile = typeof File !== 'undefined' && source instanceof File
    const url = isFile ? URL.createObjectURL(source) : source
    const element = document.createElement(type === 'VIDEO' ? 'video' : 'audio')
    let done = false

    const finish = (value) => {
      if (done) return
      done = true
      clearTimeout(timer)
      if (isFile) URL.revokeObjectURL(url)
      element.removeAttribute('src')
      element.load()
      resolve(value)
    }

    const timer = setTimeout(() => finish(null), timeoutMs)
    element.preload = 'metadata'
    element.onloadedmetadata = () => {
      const seconds = Math.round(element.duration * 1000) / 1000
      finish(Number.isFinite(seconds) ? seconds : null)
    }
    element.onerror = () => finish(null)
    element.src = url
  })
}

export function canOpenMedia(source, type) {
  const isFile = typeof source !== 'string'
  const url = isFile ? URL.createObjectURL(source) : source
  return new Promise(resolve => {
    const finish = (works) => {
      if (isFile) URL.revokeObjectURL(url)
      resolve(works)
    }
    if (type === 'IMAGE') {
      const image = new Image()
      image.onload = () => finish(true)
      image.onerror = () => finish(false)
      image.src = url
      return
    }
    const media = document.createElement(type === 'VIDEO' ? 'video' : 'audio')
    media.oncanplaythrough = () => finish(true)
    media.onerror = () => finish(false)
    media.preload = 'auto'
    media.src = url
  })
}
