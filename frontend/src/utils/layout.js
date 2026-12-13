export const NARROW_WINDOW = 900

export function sidebarStartsOpen (width) {
  return !(Number(width) > 0) || Number(width) >= NARROW_WINDOW
}
