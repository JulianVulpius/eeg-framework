import { describe, expect, it } from 'vitest'
import { TOURS } from '@/utils/help/tours'
import { packsFor, taskAdded, taskComponentName, TEMPLATE_PLACES } from '@/utils/studies/templates'
import { menuRoutes } from '../menuPages'

describe('ready content where it is needed', () => {
  const PACKS = [
    { id: 'markers', kind: 'markers' }, { id: 'mood', kind: 'form' }, { id: 'texts', kind: 'texts' },
    { id: 'consent', kind: 'consent' }, { id: 'demographics', kind: 'form' }
  ]

  it('each page shows its own kind of packs', () => {
    expect(packsFor(PACKS, 'forms').map(pack => pack.id)).toEqual(['mood', 'demographics'])
    expect(packsFor(PACKS, 'components').map(pack => pack.id)).toEqual(['texts', 'consent'])
    expect(packsFor(PACKS, 'markers').map(pack => pack.id)).toEqual(['markers'])
    expect(packsFor(PACKS, 'nonsense')).toEqual([])
    expect(packsFor(null, 'forms')).toEqual([])
    expect(TEMPLATE_PLACES.components.tasks).toBe(true)
  })

  it('a ready task counts as there in either language', () => {
    expect(taskComponentName(' Oddball (Töne) ', 'de')).toBe('Vorlage: Oddball (Töne)')
    expect(taskComponentName('Oddball (tones)', 'en')).toBe('Template: Oddball (tones)')
    const titles = { de: 'Oddball (Töne)', en: 'Oddball (tones)' }
    expect(taskAdded(titles, [{ name: 'template – oddball (TONES)' }])).toBe(true)
    expect(taskAdded(titles, [{ name: 'Vorlage: Stroop' }])).toBe(false)
  })

  it('there is no page "Vorlagen" beside the four pages that offer templates', () => {
    expect(menuRoutes).not.toContain('/events/templates')
    for (const item of TOURS) expect(JSON.stringify(item.steps), item.id).not.toContain('/events/templates')
  })
})

describe('templates', () => {
  const files = import.meta.glob('../../../src/**/*.vue', { query: '?raw', import: 'default', eager: true })
  const EVERYWHERE = ['RouterLink', 'RouterView', 'Teleport', 'Transition', 'TransitionGroup', 'KeepAlive', 'Suspense']

  it('every component a template uses is imported there', () => {
    const missing = []
    for (const [file, source] of Object.entries(files)) {
      const script = source.slice(source.lastIndexOf('<script setup'))
      const template = source.slice(0, source.lastIndexOf('</template>'))
      for (const name of new Set([...template.matchAll(/<([A-Z][A-Za-z]+)[\s/>]/g)].map(match => match[1]))) {
        if (!EVERYWHERE.includes(name) && !new RegExp(`(import|const)\\s+(\\{[^}]*)?${name}\\b`).test(script)) missing.push(`${file.split('/').pop()}: ${name}`)
      }
    }
    expect(Object.keys(files).length).toBeGreaterThan(150)
    expect(missing).toEqual([])
  })
})
