export const TEMPLATE_PLACES = Object.freeze({
  forms: Object.freeze({ kinds: ['form'], tasks: false, area: 'metadata' }),
  components: Object.freeze({ kinds: ['texts', 'consent'], tasks: true, area: 'studies' }),
  markers: Object.freeze({ kinds: ['markers'], tasks: false, area: 'triggers' }),
  appointments: Object.freeze({ kinds: [], tasks: false, experiments: true, area: 'studies' })
})

export const PACK_ICONS = Object.freeze({ form: 'form', consent: 'signature', texts: 'text', markers: 'flag' })

export const EXPERIMENT_ICONS = Object.freeze({ alpha_eyes: 'eye', stimuli_compare: 'music' })

export function packsFor (packs, place) {
  const kinds = TEMPLATE_PLACES[place]?.kinds || []
  return (Array.isArray(packs) ? packs : [])
    .filter(pack => kinds.includes(pack?.kind))
    .sort((a, b) => kinds.indexOf(a.kind) - kinds.indexOf(b.kind))
}

export const TASK_PREFIX = Object.freeze({ de: 'Vorlage', en: 'Template' })
export function taskComponentName (title, language) {
  return `${TASK_PREFIX[language === 'en' ? 'en' : 'de']}: ${String(title || '').trim()}`
}

export function taskAdded (titles, components) {
  const names = ['de', 'en'].map(language => taskComponentName(titles[language], language).toLowerCase())
    .flatMap(name => [name, name.replace(': ', ' – ')])
  return (components || []).some(component => names.includes(String(component?.name || '').toLowerCase()))
}

