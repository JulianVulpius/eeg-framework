import { isSame } from '@/utils/values'

export const STEP_HELP = {
  design: '3-eine-studie-aufbauen-studienleitung',
  subjects: '3-eine-studie-aufbauen-studienleitung',
  devices: '3-eine-studie-aufbauen-studienleitung',
  sessions: '5-eine-sitzung-durchfuhren-versuchsleitung',
  evaluate: '7-auswertung'
}
export const STEP_KEYS = Object.keys(STEP_HELP)
export const START_HELP = 'einstieg-der-weg-zur-ersten-studie'
export const BADGE = { done: 'badge-success', next: 'badge-accent', open: 'badge-neutral', optional: 'badge-neutral', ready: 'badge-accent' }

const stepLinks = (eventId) => {
  const part = (tab, labelKey) => ({ to: `/events/${eventId}?tab=${tab}`, labelKey, needs: '/events' })
  return {
    design: [part('design', 'roadmap.open_design'), { to: '/events/page-groups', labelKey: 'nav.page_groups' }],
    subjects: [part('subjects', 'roadmap.open_subjects')],
    devices: [part('design', 'roadmap.open_design'), { to: '/sessions/devices', labelKey: 'nav.devices' }],
    sessions: [{ to: `/sessions/list?study=${eventId}`, needs: '/sessions/list', labelKey: 'nav.sessions' }],
    evaluate: [
      { to: `/sessions/analysis?event=${eventId}`, needs: '/sessions/analysis', labelKey: 'nav.study_analysis' },
      { to: '/sessions/analysis/builder', labelKey: 'nav.analysis_builder' },
      { to: `/sessions/export?event=${eventId}`, needs: '/sessions/export', labelKey: 'nav.session_export' }
    ]
  }
}

const DETAILS = {
  design: ({ groups = 0, phases = 0, empty_phases: empty, empty_groups: without }) => [
    ['detail', { groups, phases }], empty && ['empty', { n: empty }], without && ['without', { n: without }]
  ],
  subjects: ({ assigned = 0, ungrouped }) => [['detail', { assigned }], ungrouped && ['ungrouped', { n: ungrouped }]],
  devices: ({ pool = 0 }) => [['detail', { pool }]],
  sessions: ({ complete = 0, expected, started }) => [
    expected ? ['detail', { complete, expected }] : ['none'], started && ['started', { n: started }]
  ],
  evaluate: ({ complete }) => [complete ? ['detail', { complete }] : ['none']]
}

export function stepDetails (step) {
  const lines = DETAILS[step.key]?.(step) || []
  return lines.filter(Boolean).map(([name, params = {}]) => ({ key: `roadmap.${step.key}.${name}`, params }))
}

export function roadmapSteps (data, { canOpen = () => true, skip = [] } = {}) {
  const eventId = data?.event?.id
  if (!eventId || !Array.isArray(data.steps)) return []
  const links = stepLinks(eventId)
  return data.steps.filter(step => STEP_KEYS.includes(step.key) && !skip.includes(step.key)).map(step => ({
    key: step.key,
    state: BADGE[step.state] ? step.state : 'open',
    titleKey: `roadmap.${step.key}.title`,
    textKey: `roadmap.${step.key}.text`,
    details: stepDetails(step),
    links: links[step.key].filter(link => canOpen(link.needs || link.to)).map(({ to, labelKey }) => ({ to, labelKey })),
    help: STEP_HELP[step.key]
  }))
}

export function chooseStudy (studies, remembered) {
  const list = Array.isArray(studies) ? studies : []
  const wanted = list.find(study => isSame(study.id, remembered))
  return (wanted || list.find(study => !study.is_practice) || list[0] || null)?.id ?? null
}

export const STUDY_LIMIT = 5

export function sessionProgress (roadmap) {
  const step = (roadmap?.steps || []).find(entry => entry.key === 'sessions')
  return { complete: step?.complete || 0, expected: step?.expected || 0 }
}
