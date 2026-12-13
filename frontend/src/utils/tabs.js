export const tabIdFor = (prefix, key) => `${prefix}-tab-${String(key).replace(/[^\w-]/g, '_')}`

export const panelIdFor = (prefix) => `${prefix}-panel`

export function nextTabKey (keys, current, key) {
  if (!Array.isArray(keys) || !keys.length) return null
  const at = Math.max(keys.indexOf(current), 0)
  switch (key) {
    case 'ArrowRight':
      return keys[(at + 1) % keys.length]
    case 'ArrowLeft':
      return keys[(at - 1 + keys.length) % keys.length]
    case 'Home':
      return keys[0]
    case 'End':
      return keys[keys.length - 1]
    default:
      return null
  }
}
