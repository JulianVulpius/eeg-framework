export const PREFERENCE_CHOICES = Object.freeze({
  toast_position: ['bottom-center', 'bottom-right', 'bottom-left', 'top-right', 'top-center', 'top-left'],
  toast_duration: ['normal', 'short', 'long'],
  font_scale: ['normal', 'large', 'larger'],
  density: ['comfortable', 'compact'],
  motion: ['system', 'reduced'],
  id_column: ['hidden', 'shown']
})
export const DEFAULT_PREFERENCES = Object.freeze(Object.fromEntries(
  Object.entries(PREFERENCE_CHOICES).map(([key, values]) => [key, values[0]])))
export const PREFERENCE_VALUE_LABELS = Object.freeze({
  toast_position: 'positions', toast_duration: 'durations', font_scale: 'fonts', density: 'densities', motion: 'motions',
  id_column: 'id_columns'
})

export function differsFromDefaults (lab) {
  const values = withDefaults(lab)
  return Object.keys(DEFAULT_PREFERENCES).some(key => values[key] !== DEFAULT_PREFERENCES[key])
}

export function standardWith (stored, key, value) {
  const next = { ...(stored || {}), [key]: value }
  if (value === DEFAULT_PREFERENCES[key]) delete next[key]
  return next
}

const DURATION_MS = { short: 2500, normal: 4500, long: 8000 }
const SLOW_TYPES = new Set(['error', 'warning'])

export function withDefaults (stored) {
  const result = { ...DEFAULT_PREFERENCES }
  for (const [key, value] of Object.entries(stored || {})) {
    if (PREFERENCE_CHOICES[key]?.includes(value)) result[key] = value
  }
  return result
}

export function toastDuration (preferences, type = 'success') {
  const base = DURATION_MS[withDefaults(preferences).toast_duration]
  return SLOW_TYPES.has(type) ? Math.round(base * 1.6) : base
}

export function toastPlacement (position) {
  const [vertical, horizontal] = (PREFERENCE_CHOICES.toast_position.includes(position) ? position : DEFAULT_PREFERENCES.toast_position).split('-')
  return { vertical, horizontal }
}

export function applyPreferences (preferences, root) {
  if (!root?.setAttribute) return
  const values = withDefaults(preferences)
  root.setAttribute('data-font-scale', values.font_scale)
  root.setAttribute('data-density', values.density)
  root.setAttribute('data-motion', values.motion)
}
