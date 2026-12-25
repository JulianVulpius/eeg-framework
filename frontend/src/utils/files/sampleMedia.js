export function toneWav ({ seconds = 1, hz = 440, rate = 22050, volume = 0.4 } = {}) {
  const count = Math.max(1, Math.round(seconds * rate))
  const bytes = new Uint8Array(44 + count * 2)
  const view = new DataView(bytes.buffer)
  const ascii = (offset, text) => { for (let i = 0; i < text.length; i++) view.setUint8(offset + i, text.charCodeAt(i)) }
  ascii(0, 'RIFF')
  view.setUint32(4, 36 + count * 2, true)
  ascii(8, 'WAVE')
  ascii(12, 'fmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, 1, true)
  view.setUint32(24, rate, true)
  view.setUint32(28, rate * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  ascii(36, 'data')
  view.setUint32(40, count * 2, true)
  const fade = Math.min(count / 2, rate * 0.02)
  for (let i = 0; i < count; i++) {
    const envelope = Math.min(1, i / fade, (count - 1 - i) / fade)
    view.setInt16(44 + i * 2, Math.round(Math.sin(2 * Math.PI * hz * i / rate) * volume * envelope * 32767), true)
  }
  return bytes
}

export const SAMPLE_TONE_NAME = 'beispielton.wav'
export const SAMPLE_PICTURE_NAME = 'beispielbild.png'

export function sampleToneFile () {
  return new File([toneWav()], SAMPLE_TONE_NAME, { type: 'audio/wav' })
}

export function drawSamplePicture (context, width, height, text = '') {
  context.fillStyle = '#eef2f7'
  context.fillRect(0, 0, width, height)
  context.fillStyle = '#3b82f6'
  context.beginPath()
  context.arc(width * 0.27, height * 0.45, height * 0.2, 0, Math.PI * 2)
  context.fill()
  context.fillStyle = '#f59e0b'
  context.fillRect(width * 0.43, height * 0.25, height * 0.4, height * 0.4)
  context.fillStyle = '#10b981'
  context.beginPath()
  context.moveTo(width * 0.78, height * 0.25)
  context.lineTo(width * 0.92, height * 0.65)
  context.lineTo(width * 0.64, height * 0.65)
  context.closePath()
  context.fill()
  if (text) {
    context.fillStyle = '#1f2937'
    context.font = `${Math.round(height * 0.09)}px system-ui, "Segoe UI", Arial, sans-serif`
    context.textAlign = 'center'
    context.fillText(text, width / 2, height * 0.87)
  }
}

export function samplePictureFile (text = '') {
  const canvas = document.createElement('canvas')
  canvas.width = 800
  canvas.height = 600
  drawSamplePicture(canvas.getContext('2d'), canvas.width, canvas.height, text)
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(new File([blob], SAMPLE_PICTURE_NAME, { type: 'image/png' })) : reject(new Error('no picture'))),
      'image/png'
    )
  })
}
