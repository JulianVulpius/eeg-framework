import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { extraPages, menuStructure, quickActions } from '@/config/menuConfig'
import { entryScore, pageEntries, searchEntries } from '@/utils/quickSearch'
import { STANDARD_TYPE_NAMES, componentTypeKey, componentTypeName } from '@/utils/componentTypes'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'src')
const ROOT = path.resolve(SRC, '..', '..')
const read = (file) => fs.readFileSync(path.join(SRC, ...file.split('/')), 'utf8')
const locale = (name) => JSON.parse(read(`locales/${name}.json`))
const translator = (messages) => (key) => key.split('.').reduce((node, part) => node?.[part], messages) ?? key

describe('the quick search knows the former names (iteration 26)', () => {
  const entriesIn = (name) => pageEntries({ menu: menuStructure, quickActions, extraPages, t: translator(locale(name)) })
  const first = (name, query) => searchEntries(entriesIn(name), query)[0]

  it('leads from the old word to the page with its new name', () => {
    const expected = {
      Events: '/events', 'Seiten-Gruppen': '/events/page-groups', 'page groups': '/events/page-groups', Phasen: '/events/page-groups',
      'Metadaten-Definitionen': '/metadata/definitions', 'Metadata Definitions': '/metadata/definitions',
      'Metadaten-Gruppen': '/metadata/groups', 'Session starten': '/sessions/launcher', 'Launch Session': '/sessions/launcher',
      'Session Historie': '/sessions/history', 'Unicorn Play': '/sessions/control', Sitzungssteuerung: '/sessions/control',
      Items: '/stimuli/items', 'Komponenten-Typen': '/masterdata/component-types'
    }
    for (const name of ['de', 'en']) {
      for (const [query, route] of Object.entries(expected)) {
        expect(first(name, query)?.route, `${name}: „${query}“`).toBe(route)
      }
    }
    expect(first('de', 'Events').label).toBe('Studien')
    expect(first('en', 'Events').label).toBe('Studies')
  })

  it('never shows a former name and ranks it below a page that is really called so', () => {
    const entries = [
      { kind: 'page', label: 'Studien', context: 'Studienaufbau', route: '/events', also: 'Events' },
      { kind: 'page', label: 'Events der Woche', context: '', route: '/somewhere' }
    ]
    expect(searchEntries(entries, 'events').map(entry => entry.route)).toEqual(['/somewhere', '/events'])
    expect(entryScore(entries[0], ['events'])).toBe(1)
    expect(entryScore(entries[0], ['events', 'xyz'])).toBe(0)
    expect(entryScore({ label: 'Seiten', context: 'Studienaufbau' }, ['events'])).toBe(0)
    expect(entriesIn('de').find(entry => entry.route === '/events/pages')).toEqual(
      { kind: 'page', label: 'Seiten', context: 'Studienaufbau', route: '/events/pages' })
  })

  it('a former name does not hide a page that carries the word in its name today', () => {
    expect(first('de', 'Fragebogen').route).toBe('/sessions/take-home')
    expect(searchEntries(entriesIn('de'), 'Fragebogen').map(entry => entry.route)).toContain('/metadata/groups')
  })
})

describe('names of the component types (iteration 26)', () => {
  const de = translator(locale('de')); const en = translator(locale('en'))

  it('shows a standard type in the language of the account', () => {
    const form = { id: 2, identifier: 'METADATA_FORM', name: 'Questionnaire' }
    expect(componentTypeName(form, de)).toBe('Fragebogen')
    expect(componentTypeName(form, en)).toBe('Questionnaire')
    expect(componentTypeName({ identifier: 'RECORDING_UPLOAD', name: 'Recording Upload' }, de)).toBe('Upload einer Aufnahme')
    expect(componentTypeName({ identifier: 'DEVICE_SETUP', name: ' Device Setup ' }, de)).toBe('Geräte-Setup')
  })

  it('keeps a name a lab chose itself', () => {
    expect(componentTypeName({ identifier: 'METADATA_FORM', name: 'Fragebogen (kurz)' }, de)).toBe('Fragebogen (kurz)')
    expect(componentTypeName({ identifier: 'METADATA_FORM', name: 'Questionnaire 2' }, de)).toBe('Questionnaire 2')
    expect(componentTypeName({ identifier: 'MY_TASK', name: 'Meine Aufgabe' }, de)).toBe('Meine Aufgabe')
    expect(componentTypeKey({ identifier: 'MY_TASK', name: 'Text' })).toBe('')
    expect(componentTypeName(null, de)).toBe('')
    expect(componentTypeName({ identifier: 'TEXT_BLOCK' }, de)).toBe('')
  })

  it('has a text in both languages for every standard type', () => {
    for (const identifier of Object.keys(STANDARD_TYPE_NAMES)) {
      for (const t of [de, en]) expect(t(`component_types.${identifier}`), identifier).not.toBe(`component_types.${identifier}`)
    }
    expect(Object.keys(locale('de').component_types).sort()).toEqual(Object.keys(STANDARD_TYPE_NAMES).sort())
  })

  it('knows every type the component page handles, under the name its migration gives it', () => {
    const page = read('views/events/ComponentManagerView.vue')
    const handled = [...new Set([...page.matchAll(/identifier === '([A-Z_]+)'/g)].map(match => match[1]))]
    expect(handled.length).toBeGreaterThanOrEqual(5)
    expect(handled.filter(identifier => !STANDARD_TYPE_NAMES[identifier])).toEqual([])
    expect(page).toContain('componentTypeName(type, t)')
    const migrations = path.join(ROOT, 'backend', 'eeg_api', 'migrations')
    if (!fs.existsSync(migrations)) return
    const sources = fs.readdirSync(migrations).filter(name => name.endsWith('.py')).map(name => fs.readFileSync(path.join(migrations, name), 'utf8')).join('\n')
    for (const [identifier, name] of Object.entries(STANDARD_TYPE_NAMES)) {
      const listed = new RegExp(`\\('${identifier}', '${name}',`).test(sources)
      const single = new RegExp(`name, n = '${name}', 2[\\s\\S]{0,300}identifier='${identifier}'`).test(sources)
      expect(listed || single, `${identifier} heißt in keiner Migration „${name}“`).toBe(true)
    }
  })
})
