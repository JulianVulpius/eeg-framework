export const PICTURE_BACKGROUND = '#ffffff'

export function imageFileName (title, extension = 'png') {
  const name = String(title || '').replace(/[\\/:*?"<>|]+/g, ' - ').replace(/\s+/g, ' ').replace(/^[\s-]+|[\s-]+$/g, '').slice(0, 80)
  return `${name || 'Diagramm'}.${extension}`
}

const toBlob = (canvas) =>
  new Promise((resolve, reject) => canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('no picture'))), 'image/png'))

export function canvasCopy (canvas, background = PICTURE_BACKGROUND) {
  const copy = document.createElement('canvas')
  copy.width = canvas.width
  copy.height = canvas.height
  const context = copy.getContext('2d')
  context.fillStyle = background
  context.fillRect(0, 0, copy.width, copy.height)
  context.drawImage(canvas, 0, 0)
  return copy
}

export const copyToPng = (copy) => toBlob(copy)

const SVG_STYLES = ['fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-dasharray', 'opacity', 'color', 'font-family', 'font-size',
  'font-weight', 'text-anchor', 'dominant-baseline']

export function standaloneSvg (svg) {
  const copy = svg.cloneNode(true)
  const originals = [svg, ...svg.querySelectorAll('*')]
  const copies = [copy, ...copy.querySelectorAll('*')]
  originals.forEach((node, index) => {
    const style = getComputedStyle(node)
    for (const name of SVG_STYLES) {
      const value = style.getPropertyValue(name)
      if (value) copies[index].style.setProperty(name, value)
    }
  })
  copy.querySelectorAll('title').forEach(node => node.remove())
  copy.setAttribute('xmlns', 'http://www.w3.org/2000/svg')
  const box = svg.getBoundingClientRect()
  copy.setAttribute('width', Math.max(1, Math.round(box.width)))
  copy.setAttribute('height', Math.max(1, Math.round(box.height)))
  return copy
}

export function svgCopyToPng (copy, background = PICTURE_BACKGROUND, scale = 2) {
  const width = Number(copy.getAttribute('width')) || 1
  const height = Number(copy.getAttribute('height')) || 1
  const source = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(new XMLSerializer().serializeToString(copy))}`
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => {
      const canvas = document.createElement('canvas')
      canvas.width = width * scale
      canvas.height = height * scale
      const context = canvas.getContext('2d')
      context.fillStyle = background
      context.fillRect(0, 0, canvas.width, canvas.height)
      context.drawImage(image, 0, 0, canvas.width, canvas.height)
      toBlob(canvas).then(resolve, reject)
    }
    image.onerror = () => reject(new Error('no picture'))
    image.src = source
  })
}

const makers = new WeakMap()

export function registerPicture (element, make) {
  if (!element) return
  if (make) {
    makers.set(element, make)
    element.setAttribute('data-picture', '')
  } else {
    makers.delete(element)
    element.removeAttribute('data-picture')
  }
}

export async function picturesIn (root) {
  const pictures = []
  for (const element of root ? root.querySelectorAll('[data-picture]') : []) {
    const make = makers.get(element)
    if (!make) continue
    try {
      const blob = await make()
      if (blob) pictures.push(blob)
    } catch {}
  }
  return pictures
}
