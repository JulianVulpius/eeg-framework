import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { BACKEND, SRC, flatten, loadPlainModule, parseLocale, read, rel, routeExists, walk } from './support.js'

const views = walk(path.join(SRC, 'views'), ['.vue'])
const records = loadPlainModule('frontend/src/utils/recordNames.js')
const creators = loadPlainModule('frontend/src/utils/creators.js')
const standard = loadPlainModule('frontend/src/utils/standardTexts.js')
const layout = loadPlainModule('frontend/src/utils/layout.js')
const locales = { de: flatten(parseLocale('de').data), en: flatten(parseLocale('en').data) }

describe('buttons and dialogs name what they create', () => {
  it('every kind of record has a text for new and for edit in both languages', () => {
    for (const lang of ['de', 'en']) {
      for (const record of records.RECORDS) {
        expect(locales[lang][`records.${record}.new`], `${lang} ${record}`).toBeTruthy()
        expect(locales[lang][`records.${record}.edit`], `${lang} ${record}`).toBeTruthy()
      }
      const known = new Set(records.RECORDS)
      const texts = Object.keys(locales[lang]).filter(key => key.startsWith('records.')).map(key => key.split('.')[1])
      expect(texts.filter(record => !known.has(record)), lang).toEqual([])
    }
  })

  it('a page is found with a query, with a trailing slash and under the categories', () => {
    expect(records.recordOfPage('/events')).toBe('study')
    expect(records.recordOfPage('/events/')).toBe('study')
    expect(records.recordOfPage('/masterdata/subjects?search=P-001')).toBe('subject')
    expect(records.recordOfPage('/categories/stimulus')).toBe('category')
    expect(records.recordOfPage('/events/12')).toBe('')
    expect(records.recordOfPage('')).toBe('')
    expect(records.recordOfPage(undefined)).toBe('')
  })

  it('every page with a name exists in the router', () => {
    const source = read(path.join(SRC, 'utils', 'recordNames.js'))
    const pages = [...source.matchAll(/'(\/[a-z/-]+)': '/g)].map(match => match[1])
    expect(pages.length).toBeGreaterThan(15)
    expect(pages.filter(page => !routeExists(page))).toEqual([])
  })

  it('no list falls back to the general title of a dialog', () => {
    const general = views.filter(file => /modal\.(add|edit)_record/.test(read(file))).map(rel)
    expect(general).toEqual([])
    expect(read(path.join(SRC, 'composables', 'useCrud.js'))).toContain('records.${record}.')
  })
})

describe('the column of the creator only appears when it tells something', () => {
  it('one creator or none is no reason for a column, two are', () => {
    expect(creators.hasSeveralCreators([])).toBe(false)
    expect(creators.hasSeveralCreators(undefined)).toBe(false)
    expect(creators.hasSeveralCreators([{ creator: 'anna' }, { creator: 'anna' }])).toBe(false)
    expect(creators.hasSeveralCreators([{ creator: '' }, { creator: null }, {}])).toBe(false)
    expect(creators.hasSeveralCreators([{ creator: 'anna' }, { creator: 'ben' }])).toBe(true)
    expect(creators.hasSeveralCreators([{ creator: 'anna' }, { creator: '' }])).toBe(true)
  })

  it('every list that asks hides the head and the cell together', () => {
    const asking = views.filter(file => read(file).includes('hasSeveralCreators'))
    expect(asking.length).toBe(9)
    for (const file of asking) {
      const source = read(file)
      expect(source, rel(file)).toMatch(/<th v-if="showCreator"/)
      expect(source, rel(file)).toMatch(/<td v-if="showCreator"/)
      expect(source, rel(file)).toContain('showCreator ? 0 : 1')
    }
  })
})

describe('texts the app ships are shown in the language of the app', () => {
  const seed = read(path.join(BACKEND, 'eeg_api', 'migrations', '0002_standard_data.py'))

  it('every shipped description is the text of the first installation and has a translation', () => {
    let count = 0
    for (const [kind, entries] of Object.entries(standard.STANDARD_DESCRIPTIONS)) {
      for (const [identifier, text] of Object.entries(entries)) {
        count += 1
        expect(seed.includes(text), `${kind}.${identifier}`).toBe(true)
        for (const lang of ['de', 'en']) {
          expect(locales[lang][`standard_descriptions.${kind}.${identifier}`], `${lang} ${kind}.${identifier}`).toBeTruthy()
        }
      }
    }
    expect(count).toBe(20)
  })

  it('an unchanged text is translated, a text somebody wrote stays as written', () => {
    const t = (key) => `<${key}>`
    const shipped = standard.STANDARD_DESCRIPTIONS.modalities.EDA
    expect(standard.standardDescription('modalities', 'EDA', shipped, t)).toBe('<standard_descriptions.modalities.EDA>')
    expect(standard.standardDescription('modalities', 'EDA', ` ${shipped} `, t)).toBe('<standard_descriptions.modalities.EDA>')
    expect(standard.standardDescription('modalities', 'EDA', 'Hautleitwert am Finger', t)).toBe('Hautleitwert am Finger')
    expect(standard.standardDescription('modalities', 'OWN', shipped, t)).toBe(shipped)
    expect(standard.standardDescription('modalities', 'EDA', null, t)).toBe('')
    expect(standard.standardDescription('unknown', 'EDA', 'x', t)).toBe('x')
  })
})

describe('a narrow window starts with the page, not with the menu', () => {
  it('the menu starts closed below the limit and open otherwise', () => {
    expect(layout.NARROW_WINDOW).toBe(900)
    expect(layout.sidebarStartsOpen(1366)).toBe(true)
    expect(layout.sidebarStartsOpen(900)).toBe(true)
    expect(layout.sidebarStartsOpen(899)).toBe(false)
    expect(layout.sidebarStartsOpen(768)).toBe(false)
    expect(layout.sidebarStartsOpen(0)).toBe(true)
    expect(layout.sidebarStartsOpen(undefined)).toBe(true)
  })

  it('the buttons of a row stay in reach in the session history as well', () => {
    const tables = read(path.join(SRC, 'assets', 'styles', 'components', 'tables.css'))
    expect(tables).toMatch(/\.table-container > \.tree-table \.actions-cell\s*\{[^}]*position: sticky;[^}]*right: calc\(-1 \* var\(--page-pad\)\)/)
  })
})
