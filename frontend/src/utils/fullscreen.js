export const isFullscreen = (doc) => Boolean(doc?.fullscreenElement)

export function toggleFullscreen (doc) {
  try {
    if (isFullscreen(doc)) return Promise.resolve(doc.exitFullscreen?.()).catch(() => {})
    return Promise.resolve(doc?.documentElement?.requestFullscreen?.()).catch(() => {})
  } catch {
    return Promise.resolve()
  }
}
