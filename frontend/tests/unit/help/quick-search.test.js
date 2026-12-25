import { describe, expect, it } from 'vitest'
import { extraPages, menuStructure } from '@/config/menuConfig'
import { entryScore, normalize, pageEntries, recordEntries, searchEntries, wordScore } from '@/utils/help/quickSearch'
import { locale } from '../support.js'

describe('quick search', () => {
  const t = (key) => ({
    'nav.events': 'Studien', 'nav.pages': 'Seiten', 'nav.subjects': 'Probanden', 'nav.master_data': 'Stammdaten',
    'nav.sessions': 'Sitzung starten', 'search.home': 'Startseite'
  }[key] || key)
  const menu = [
    { titleKey: 'nav.run', items: [{ labelKey: 'nav.sessions', route: '/sessions/list' }] },
    { titleKey: 'nav.events', items: [{ labelKey: 'nav.events', route: '/events' }, { labelKey: 'nav.pages', route: '/events/pages' }] },
    { titleKey: 'nav.master_data', items: [{ labelKey: 'nav.subjects', route: '/masterdata/subjects' }] }
  ]
  const pages = pageEntries({ menu, extraPages: [{ labelKey: 'search.home', route: '/' }], t })
  const records = recordEntries({
    studies: [{ id: 3, name: 'Emotionsstudie 2026' }, { id: 4, name: 'Übungs-Studie' }],
    subjects: [{ id: 9, identifier: 'P-004', firstname: 'Erika', lastname: 'Müller' }]
  })
  const all = [...pages, ...records]
  const labels = (query) => searchEntries(all, query).map(entry => entry.label)

  it('ignores case and accents', () => {
    expect(normalize('  Übungs-Studie ')).toBe('ubungs-studie')
    expect(labels('ubungs')).toEqual(['Übungs-Studie'])
    expect(labels('MÜLLER')).toEqual([])
    expect(labels('p-004')).toEqual(['P-004'])
    expect(labels('Emotions-Studie')).toEqual(['Emotionsstudie 2026'])
  })

  it('ranks: start of the label, start of a word, somewhere, only the section', () => {
    expect(wordScore('sitzung starten', 'sit')).toBe(3)
    expect(wordScore('sitzung starten', 'sta')).toBe(2)
    expect(wordScore('sitzung starten', 'art')).toBe(1)
    expect(wordScore('sitzung starten', 'xyz')).toBe(0)
    expect(labels('st')).toEqual(['Studien', 'Startseite', 'Sitzung starten', 'Übungs-Studie', 'Emotionsstudie 2026', 'Seiten', 'Probanden'])
    expect(entryScore({ label: 'Probanden', context: 'Stammdaten' }, ['stamm'])).toBeGreaterThan(0)
    expect(entryScore({ label: 'Probanden', context: 'Stammdaten' }, ['stamm', 'xyz'])).toBe(0)
  })

  it('needs every typed word and finds nothing for an empty search', () => {
    expect(labels('emotion 2026')).toEqual(['Emotionsstudie 2026'])
    expect(labels('emotion 2027')).toEqual([])
    expect(labels('   ')).toEqual([])
    expect(searchEntries(all, 's', 2).length).toBe(2)
  })

  it('offers only pages the rights allow, each once, and leads to the right place', () => {
    const allowed = pageEntries({ menu: [menu[1], menu[1], menu[2]], t, canOpen: (route) => route !== '/masterdata/subjects' })
    expect(allowed.map(entry => entry.route)).toEqual(['/events', '/events/pages'])
    expect(allowed[1]).toEqual({ kind: 'page', label: 'Seiten', context: 'Studien', route: '/events/pages' })
    expect(records[0].route).toBe('/events/3')
    expect(records[2].route).toEqual({ path: '/masterdata/subjects', query: { search: 'P-004' } })
    expect(JSON.stringify(records[2])).not.toContain('Müller')
  })
})

const translator = (messages) => (key) => key.split('.').reduce((node, part) => node?.[part], messages) ?? key

describe('the quick search knows the former names', () => {
  const entriesIn = (name) => pageEntries({ menu: menuStructure, extraPages, t: translator(locale(name)) })
  const first = (name, query) => searchEntries(entriesIn(name), query)[0]

  it('leads from the old word to the page with its new name', () => {
    const expected = {
      Events: '/events', 'Seitengruppen': '/events/page-groups', 'page groups': '/events/page-groups', Phasen: '/events/page-groups',
      'Metadatendefinitionen': '/metadata/definitions', 'Metadata Definitions': '/metadata/definitions',
      'Metadatengruppen': '/metadata/groups', 'Session starten': '/sessions/list', 'Launch Session': '/sessions/list', 'Sitzung starten': '/sessions/list', Sitzungsverlauf: '/sessions/list',
      'Session Historie': '/sessions/list', 'Unicorn Play': '/sessions/control', Sitzungssteuerung: '/sessions/control',
      Items: '/stimuli/items', Stammdaten: '/masterdata/locations', Register: '/metadata/registry'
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
      { kind: 'page', label: 'Seiten', context: 'Termine', route: '/events/pages' })
  })

  it('a former name does not hide a page that carries the word in its name today', () => {
    expect(first('de', 'Fragebogen').route).toBe('/sessions/take-home')
    expect(searchEntries(entriesIn('de'), 'Fragebogen').map(entry => entry.route)).toContain('/metadata/groups')
  })
})

describe('the quick search finds devices', () => {
  const entries = recordEntries({
    studies: [{ id: 1, name: 'Schlafstudie' }],
    devices: [{ id: 3, name: 'Unicorn Hybrid Black', is_active: true }, { id: 4, name: 'Smartwatch' },
      { id: 5, name: 'Altes Unicorn', is_active: false }, { id: 6, name: '' }]
  })

  it('offers active devices and opens the list of devices filtered to the one found', () => {
    expect(entries.filter(entry => entry.kind === 'device').map(entry => entry.label)).toEqual(['Unicorn Hybrid Black', 'Smartwatch'])
    const hit = searchEntries(entries, 'unicorn')
    expect(hit.map(entry => entry.label)).toEqual(['Unicorn Hybrid Black'])
    expect(hit[0].route).toEqual({ path: '/masterdata/device-models', query: { search: 'Unicorn Hybrid Black' } })
  })
})
