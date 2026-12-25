export const SHORTCUTS = [
  { id: 'search', keys: ['Strg', 'K'] },
  { id: 'help', keys: ['F1'] },
  { id: 'fullscreen', keys: ['F11'] },
  { id: 'close', keys: ['Esc'] },
  { id: 'tabs', keys: ['←', '→'] },
  { id: 'lists', keys: ['↑', '↓', 'Enter'] },
  { id: 'shortcuts', keys: ['?'] }
]

export function isShortcutKey (event) {
  if (event?.key !== '?' || event.ctrlKey || event.altKey || event.metaKey) return false
  const target = event.target
  const tag = String(target?.tagName || '').toUpperCase()
  return !(tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target?.isContentEditable)
}
