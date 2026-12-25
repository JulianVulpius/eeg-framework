export function preflightState (check) {
  if (check?.warn) return 'warn'
  if (check?.ok) return 'ok'
  if (check?.waiting) return 'wait'
  if (check?.todo) return 'todo'
  return 'err'
}

export const PREFLIGHT_ICONS = Object.freeze({
  ok: { name: 'check', tone: 'ok' }, warn: { name: 'alert', tone: 'warn' }, wait: { name: 'hourglass', tone: 'muted' },
  todo: { name: 'circle', tone: 'muted' }, err: { name: 'x', tone: 'error' }
})
export const preflightIcon = (state) => PREFLIGHT_ICONS[state] || { name: 'minus', tone: 'muted' }
