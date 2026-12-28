export const NARROW_WINDOW = 900

export function sidebarStartsOpen (width) {
  return !(Number(width) > 0) || Number(width) >= NARROW_WINDOW
}

export const pageOf = (route) => (route.meta.keep ? route.path : route.fullPath.split('#')[0])

export function scrollBlock (targetHeight, viewHeight) {
  return targetHeight > viewHeight ? 'start' : 'center'
}
