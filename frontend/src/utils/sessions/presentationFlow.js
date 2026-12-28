import { shownNumber } from '@/utils/numberText'
import { seededRandomInt, shuffle } from '@/utils/random'

const FLOW_SWITCHES = ['autoTransition', 'blackscreen', 'photodiode', 'pauseEnabled', 'shuffle']
export const emptyFlow = () => ({
  autoTransition: false, transitionTimeS: 15, blackscreen: false, photodiode: false, pauseEnabled: false, shuffle: false
})

export const flowOf = (flow) => {
  const known = { ...emptyFlow(), ...(flow || {}) }
  return {
    ...Object.fromEntries(FLOW_SWITCHES.map(name => [name, !!known[name]])),
    transitionTimeS: Number.isFinite(Number(known.transitionTimeS)) ? Number(known.transitionTimeS) : 15
  }
}

export function isSameFlow (first, second) {
  const [a, b] = [flowOf(first), flowOf(second)]
  return FLOW_SWITCHES.every(name => a[name] === b[name]) && (!a.autoTransition || a.transitionTimeS === b.transitionTimeS)
}

export function flowSummary (flow, t) {
  const known = flowOf(flow)
  return FLOW_SWITCHES.filter(name => known[name])
    .map(name => t(`presentation_flow.short.${name}`, { seconds: shownNumber(known.transitionTimeS) })).join(', ') || t('presentation_flow.short.plain')
}

export const mixedOrder = (items, seed) => shuffle(items, seededRandomInt(seed))

export function choosePlanned (planned, { playlist = null, component = null, repeat = 0 } = {}) {
  const asked = planned.find(entry => entry.component_id === component && (entry.repeat || 0) === repeat) || null
  if (asked && (!playlist || asked.playlist === playlist)) return asked
  const open = (list) => list.find(entry => !entry.shown) || list[0] || null
  return open(planned.filter(entry => entry.playlist === playlist)) || asked || open(planned)
}
