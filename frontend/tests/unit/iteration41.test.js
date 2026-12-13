import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { GUIDES, buildGuideHtml, guideFile, guideFileName, guideKey, guideLanguage, guideTitle, searchGuides } from '@/utils/guides'
import { renderMarkdown } from '@/utils/markdown'
import {
  BLOCK_TYPES, CHART_KINDS, applyStep, boxData, boxStats, boxTable, defaultJoinKeys, joinOffered, joinTables, newStep, niceTicks,
  quantile, runSteps, sourceParams
} from '@/utils/analysisBuilder'
import { extraPages } from '@/config/menuConfig'
import { helpAnchorFor } from '@/config/helpTopics'
import { BANDS as CLASSIC, bandIndex, bandList, bandName, bandValue, canComputeBands, measureParams } from '@/utils/eegBands'
import { MAX_CHART_POINTS, MAX_CHART_SERIES, checkAnalysisAddon, readAddonChart, readAddonResult } from '@/utils/analysisAddons'
import { SAMPLE_PICTURE_NAME, SAMPLE_TONE_NAME, drawSamplePicture, toneWav } from '@/utils/sampleMedia'
import { TOURS, stepKeys } from '@/utils/tours'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const read = (...parts) => fs.readFileSync(path.resolve(HERE, '..', '..', ...parts), 'utf8')
const guide = (id, language) => read('..', 'docs', 'anleitungen', guideFile(id, language))
const locale = (name) => JSON.parse(read('src', 'locales', `${name}.json`))
const lookup = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)

describe('short guides inside the app (iteration 41)', () => {
  it('every guide exists in German and English with a title, and no file is left over', () => {
    const files = fs.readdirSync(path.resolve(HERE, '..', '..', '..', 'docs', 'anleitungen')).sort()
    expect(files).toEqual(GUIDES.flatMap(g => [guideFile(g.id, 'de'), guideFile(g.id, 'en')]).sort())
    for (const g of GUIDES) {
      for (const language of ['de', 'en']) {
        const source = guide(g.id, language)
        expect(guideTitle(source), `${g.id} ${language}`).not.toBe('')
        expect(renderMarkdown(source).length, `${g.id} ${language}: sections`).toBeGreaterThan(2)
        expect(source, `${g.id} ${language}: a byline of the document it came from`).not.toMatch(/^\w{3} \d+, \d{4} · @/m)
      }
      const outline = (language) => guide(g.id, language).split('\n').filter(line => /^#{1,3} /.test(line)).map(line => line.match(/^#+/)[0])
      expect(outline('de'), g.id).toEqual(outline('en'))
    }
  })

  it('the texts of the page and of every guide exist in both languages', () => {
    const missing = []
    for (const language of ['de', 'en']) {
      const data = locale(language)
      const keys = ['guides.title', 'guides.menu', 'guides.hint', 'guides.search', 'guides.no_hits', 'guides.unknown', 'guides.for',
        'guides.minutes', 'guides.open', 'guides.download', 'guides.print', 'guides.back', 'guides.go', 'guides.pass_on',
        'guides.manual_hint', 'guides.file_footer', 'guides.tabs.guides', 'guides.tabs.tours', 'guides.tabs.keys',
        ...GUIDES.flatMap(g => [`guides.items.${guideKey(g.id)}.text`, `guides.items.${guideKey(g.id)}.for`])]
      for (const key of keys) if (!lookup(data, key)) missing.push(`${language}: ${key}`)
    }
    expect(missing).toEqual([])
  })

  it('a guide becomes one self-contained file: nothing is loaded, no script, text of the guide escaped', () => {
    const source = guide('erste-installation', 'de')
    const html = buildGuideHtml({ title: guideTitle(source), sections: renderMarkdown(source), language: 'de-DE', footer: 'Version 0.41.0 <b>' })
    expect(html.startsWith('<!DOCTYPE html>')).toBe(true)
    expect(html).toContain('<html lang="de">')
    expect(html).toContain('<title>Erste Installation – kurze Anleitung</title>')
    expect(html).toContain('<table')
    expect(html).toContain('Version 0.41.0 &lt;b&gt;')
    expect(html).not.toMatch(/<script|<link|<img|<iframe|src=|@import|url\(/i)
    expect(html).toContain('@media print')
    expect(buildGuideHtml({ title: '<img onerror=x>', sections: [] })).toContain('<title>&lt;img onerror=x&gt;</title>')
  })

  it('file names, languages and the search', () => {
    expect(guideFileName('Add-ons mit KI erstellen – kurze Anleitung')).toBe('Add-ons mit KI erstellen - kurze Anleitung.html')
    expect(guideFileName('a/b:c*?"<>|')).toBe('a b c.html')
    expect(guideFileName('')).toBe('Anleitung.html')
    expect([guideLanguage('de'), guideLanguage('de-AT'), guideLanguage('en'), guideLanguage('fr'), guideLanguage(undefined)]).toEqual(['de', 'de', 'en', 'en', 'en'])
    const entries = [{ title: 'Erste Installation', text: 'Programm installieren', plain: 'Setup' }, { title: 'Add-ons', text: 'KI', plain: 'Baustein' }]
    expect(searchGuides(entries, 'setup install').map(e => e.title)).toEqual(['Erste Installation'])
    expect(searchGuides(entries, '')).toHaveLength(2)
    expect(searchGuides(entries, 'gibtsnicht')).toEqual([])
  })

  it('the page is reachable: router, quick search, help menu, help chapter in both manuals', () => {
    const router = read('src', 'router', 'index.js')
    expect(router).toMatch(/path: 'guides',[\s\S]{0,120}GuidesView/)
    expect(router).toMatch(/path: 'guides\/:id',[\s\S]{0,120}GuidesView/)
    expect(extraPages.some(page => page.route === '/guides')).toBe(true)
    expect(read('src', 'components', 'tour', 'TourMenu.vue')).toContain('to="/guides"')
    expect(helpAnchorFor('/guides/erste-studie')).toBe('1a-kurze-anleitungen')
    expect(read('..', 'docs', 'HANDBUCH.md')).toMatch(/^## 1a\. Kurze Anleitungen$/m)
    expect(read('..', 'docs', 'MANUAL.md')).toMatch(/^## 1a\. Short guides \{#1a-kurze-anleitungen\}$/m)
    expect(read('scripts', 'build-if-needed.mjs')).toContain("'../docs/anleitungen'")
    expect(read('vite.config.js')).toContain('../docs/anleitungen')
    for (const g of GUIDES.filter(entry => entry.route)) {
      const target = g.route.split('#')[0].replace(/^\//, '')
      expect(router, g.id).toContain(`path: '${target}'`)
    }
  })
})

const LEFT = {
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' },
    { key: 'session_id', label: 'session_id', labelKey: 'builder.columns.session_id', type: 'number' },
    { key: 'label', label: 'label', labelKey: 'builder.columns.label', type: 'text' },
    { key: 'value', label: 'value', labelKey: 'builder.columns.value', type: 'number' }],
  rows: [{ subject: 'P1', session_id: 1, label: 'Bild', value: 70 }, { subject: 'P1', session_id: 1, label: 'Ton', value: 75 },
    { subject: 'P2', session_id: 2, label: 'Bild', value: 80 }, { subject: 'P3', session_id: 9, label: 'Bild', value: 60 }]
}
const RIGHT = {
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' },
    { key: 'session_id', label: 'session_id', labelKey: 'builder.columns.session_id', type: 'number' },
    { key: 'gender', label: 'gender', labelKey: 'builder.columns.gender', type: 'text' },
    { key: 'a1', label: 'Müdigkeit', type: 'number', form: 'F' }],
  rows: [{ subject: 'P1', session_id: 1, gender: 'w', a1: 3 }, { subject: 'p2 ', session_id: '2', gender: 'm', a1: 5 }]
}
const join = (fields = {}) => ({ ...newStep('join'), id: 'j', ...fields })

describe('the builder joins a second table (iteration 42)', () => {
  it('rows get the columns of their partner - by the session by itself, text keys without case and spaces', () => {
    expect(BLOCK_TYPES).toContain('join')
    expect(defaultJoinKeys(LEFT, RIGHT)).toEqual([{ left: 'session_id', right: 'session_id' }])
    const result = joinTables(LEFT, RIGHT, join())
    expect(result.table.columns.map(c => c.key)).toEqual(['subject', 'session_id', 'label', 'value', 'j_j_gender', 'j_j_a1'])
    expect(result.table.rows.map(r => r.j_j_a1)).toEqual([3, 3, 5, null])
    expect(result.warnings).toEqual([{ code: 'join_matched', params: { matched: 3, total: 4 } }])
    expect(joinTables({ ...LEFT, rows: [] }, RIGHT, join()).warnings).toEqual([])
    expect(joinOffered(LEFT, RIGHT, [{ left: 'session_id', right: 'session_id' }]).map(c => c.key)).toEqual(['gender', 'a1'])
    const inner = joinTables(LEFT, RIGHT, join({ on: [{ left: 'subject', right: 'subject' }], how: 'inner', take: ['a1'] }))
    expect(inner.table.columns.map(c => c.key)).toEqual(['subject', 'session_id', 'label', 'value', 'j_j_a1'])
    expect(inner.table.rows.map(r => [r.subject, r.j_j_a1])).toEqual([['P1', 3], ['P1', 3], ['P2', 5]])
  })

  it('what cannot be joined says why', () => {
    const twice = { ...RIGHT, rows: [...RIGHT.rows, { subject: 'P1', session_id: 1, gender: 'w', a1: 9 }] }
    expect(joinTables(LEFT, twice, join()).error).toEqual({ code: 'join_many', params: { value: '1' } })
    expect(joinTables(LEFT, RIGHT, join({ on: [{ left: 'gone', right: 'subject' }] })).error.code).toBe('column_gone')
    expect(joinTables(LEFT, RIGHT, join({ on: [{ left: 'subject', right: 'gone' }] })).error.code).toBe('join_right_gone')
    expect(joinTables(LEFT, RIGHT, join({ on: [{ left: 'subject', right: '' }] })).error.code).toBe('join_choose_keys')
    const noKeys = { columns: [{ key: 'x', label: 'x', type: 'text' }], rows: [] }
    expect(joinTables(noKeys, RIGHT, join()).error.code).toBe('join_choose_keys')
    const onlyKeys = { columns: RIGHT.columns.slice(0, 2), rows: RIGHT.rows }
    expect(joinTables(LEFT, onlyKeys, join()).error.code).toBe('join_no_columns')
    const same = { columns: [{ key: 'session_id', label: 's', type: 'number' }, { key: 'q', label: 'Müdigkeit', type: 'number' }], rows: [{ session_id: 1, q: 1 }] }
    const first = joinTables(LEFT, RIGHT, join()).table
    expect(joinTables(first, same, join({ id: 'k' })).table.columns.at(-1).label).toBe('Müdigkeit (2)')
  })

  it('in a recipe the page answers for the second table; the blocks below wait while it loads', () => {
    const steps = [newStep('source'), join(), { ...newStep('summarize'), by: ['j_j_gender'], value: 'value' }]
    const done = runSteps(LEFT, steps, { join: (step, table) => joinTables(table, RIGHT, step) })
    expect(done[2].table.rows.map(r => [r.j_j_gender, r.n])).toEqual([[null, 1], ['m', 1], ['w', 2]])
    const waiting = runSteps(LEFT, steps, { join: () => ({ pending: true }) })
    expect([waiting[1].pending, waiting[2].skipped]).toEqual([true, true])
    expect(runSteps(LEFT, steps)[1].error.code).toBe('join_no_source')
    expect(runSteps(LEFT, [newStep('source'), newStep('addon')], () => ({ table: LEFT }))[1].table).toBe(LEFT)
  })
})

describe('box plot and scale scores (iteration 42)', () => {
  it('quartiles like R and JASP (type 7), whiskers after Tukey, outliers apart', () => {
    expect([quantile([1, 2, 3, 4], 0.25), quantile([1, 2, 3, 4], 0.5), quantile([7], 0.75), quantile([], 0.5)]).toEqual([1.75, 2.5, 7, null])
    const stats = boxStats([1, 2, 3, 4, 5, 6, 7, 8, 100, 'x', null])
    expect([stats.n, stats.q1, stats.median, stats.q3, stats.low, stats.high, stats.outliers]).toEqual([9, 3, 5, 7, 1, 8, [100]])
    expect(boxStats(['x', ''])).toBe(null)
  })

  it('the chart block gives the boxes per category and series, and their numbers as a table', () => {
    expect(CHART_KINDS).toContain('box')
    const table = { columns: [{ key: 'g', label: 'Gruppe', type: 'text' }, { key: 's', label: 'Termin', type: 'text' }, { key: 'v', label: 'Wert', type: 'number' }],
      rows: [{ g: 'A', s: 'T1', v: 1 }, { g: 'A', s: 'T1', v: 3 }, { g: 'A', s: 'T2', v: 5 }, { g: 'B', s: 'T1', v: 10 }, { g: 'B', s: 'T1', v: null }] }
    const result = applyStep(table, { ...newStep('chart'), kind: 'box', x: 'g', y: 'v', series: 's' })
    expect(result.table).toBe(table)
    expect(result.chart.kind).toBe('box')
    expect(result.chart.boxes.map(b => [b.x, b.series, b.n, b.median])).toEqual([['A', 'T1', 2, 2], ['A', 'T2', 1, 5], ['B', 'T1', 1, 10]])
    const numbers = boxTable(result.chart, { x: 'Gruppe', series: 'Termin' })
    expect(numbers.columns.map(c => c.key)).toEqual(['x', 'series', 'n', 'min', 'q1', 'median', 'q3', 'max', 'outliers'])
    expect(numbers.columns[0].label).toBe('Gruppe')
    expect(boxTable(boxData(table, { x: 'g', y: 'v', series: '' })).columns.map(c => c.key)).not.toContain('series')
    expect(applyStep(table, { ...newStep('chart'), kind: 'box', x: 'g', y: 'g' }).error.code).toBe('not_a_number')
    expect(boxData(table, { x: 'g', y: 'none', series: '' }).boxes).toEqual([])
  })

  it('the axis gets round steps', () => {
    expect(niceTicks(0.3, 9.7)).toEqual([0, 2, 4, 6, 8, 10])
    expect(niceTicks(60, 80)).toEqual([60, 65, 70, 75, 80])
    expect(niceTicks(5, 5)).toEqual([4, 4.5, 5, 5.5, 6])
    expect(niceTicks(NaN, 1)).toEqual([0, 1])
  })

  it('a mean may be allowed with missing answers - only when asked for, a sum never', () => {
    const table = { columns: ['a', 'b', 'c'].map(key => ({ key, label: key, type: 'number' })), rows: [{ a: 1, b: 2, c: 3 }, { a: 1, b: null, c: 3 }, { a: null, b: null, c: 3 }] }
    const mean = (min_valid, kind = 'mean') => {
      const result = applyStep(table, { ...newStep('compute'), id: 'k', kind, columns: ['a', 'b', 'c'], min_valid })
      return result.error ? result.error.code : result.table.rows.map(row => row.calc_k)
    }
    expect(newStep('compute').min_valid).toBe('')
    expect(mean('')).toEqual([2, null, null])
    expect(mean(2)).toEqual([2, 2, null])
    expect(mean('1')).toEqual([2, 2, 3])
    expect(mean(3)).toEqual([2, null, null])
    expect([mean(0), mean(4), mean(1.5), mean('x')]).toEqual(['min_valid_range', 'min_valid_range', 'min_valid_range', 'min_valid_range'])
    expect(mean(1, 'sum')).toEqual([6, null, null])
  })

  it('every new text exists in German and English', () => {
    const missing = []
    const errors = read('src', 'utils', 'analysisBuilder.js').match(/fail\('([a-z_]+)'/g).map(m => m.slice(6, -1))
    for (const language of ['de', 'en']) {
      const data = locale(language)
      const keys = ['builder.blocks.join.title', 'builder.blocks.join.desc', 'builder.join.kind', 'builder.join.same_study', 'builder.join.on',
        'builder.join.left', 'builder.join.right', 'builder.join.how', 'builder.join.hows.left', 'builder.join.hows.inner', 'builder.join.take',
        'builder.join.take_hint', 'builder.join.note', 'builder.join.loading', 'builder.compute.min_valid', 'builder.compute.min_valid_all',
        'builder.compute.min_valid_hint', 'builder.chart.note_box', 'builder.chart.box_title', 'builder.chart.box_numbers',
        'builder.stats.q1', 'builder.stats.q3', 'builder.stats.outliers', 'builder.errors.join_choose_study', 'builder.warnings.join_matched',
        ...CHART_KINDS.map(kind => `builder.chart.kinds.${kind}`), ...errors.map(code => `builder.errors.${code}`)]
      for (const key of keys) if (!lookup(data, key)) missing.push(`${language}: ${key}`)
    }
    expect(missing).toEqual([])
    expect(read('..', 'backend', 'eeg_api', 'views', 'analysis_builder.py')).toMatch(/STEP_TYPES = \([^)]*'join'/)
  })
})

describe('own frequency bands (iteration 43)', () => {
  const OWN = [{ key: 'theta', name: 'Theta', low: 4, high: 8 }, { key: 'low_alpha', name: 'Low Alpha', low: 8, high: 10.5 }, { key: 'ripple', name: 'Ripple', low: 150, high: 250 }]

  it('the list of the server counts; without one (or with nonsense) the classic bands stay', () => {
    expect(bandList({ bands: OWN })).toEqual(OWN)
    expect(bandList(null)).toBe(CLASSIC)
    expect(bandList({ bands: [] })).toBe(CLASSIC)
    expect(bandList({ bands: [{ key: 'x', low: 9, high: 3 }, null] })).toBe(CLASSIC)
    const t = (key) => ({ 'lsl.bands.name_alpha': 'Alpha' }[key] || key)
    expect([bandName(OWN[1], t), bandName(CLASSIC[2], t), bandName(null, t)]).toEqual(['Low Alpha', 'Alpha', ''])
  })

  it('values, measures and what can be computed follow the list', () => {
    const part = { relative: [[0.1, 0.9, null]], absolute: [[5, 45, null]] }
    expect(bandValue(part, 0, 'low_alpha', true, OWN)).toBe(0.9)
    expect(bandValue(part, 0, 'ripple', false, OWN)).toBe(null)
    expect(bandValue(part, 0, 'alpha', true, OWN)).toBe(null)
    expect(bandIndex('alpha')).toBe(2)
    expect(measureParams('band:low_alpha', false, OWN)).toEqual({ measure: 'band', band: 'low_alpha', relative: 0 })
    expect(measureParams('band:alpha', true, OWN)).toEqual({})
    expect(measureParams('band:alpha', true)).toEqual({ measure: 'band', band: 'alpha', relative: 1 })
    expect([canComputeBands({ srate: 64 }), canComputeBands({ srate: 64 }, OWN), canComputeBands({ srate: 12 }, OWN), canComputeBands({ srate: 250 }, [])])
      .toEqual([false, true, false, false])
  })

  it('the builder sends the key of an own band; anything strange becomes alpha', () => {
    const band = (value) => sourceParams({ kind: 'eeg', event: '1', band: value }).band
    expect([band('low_alpha'), band('alpha'), band('Low Alpha'), band(''), band('a;drop')]).toEqual(['low_alpha', 'alpha', 'alpha', 'alpha', 'alpha'])
  })

  it('texts, switch and status line exist', () => {
    const missing = []
    for (const language of ['de', 'en']) {
      const data = locale(language)
      for (const key of ['masterdata_hints.bands_off', 'masterdata_hints.bands_on', 'masterdata_hints.bands_none', 'masterdata_hints.bands_left_out',
        'masterdata_hints.bands_change', 'settings.bands_from_masterdata', 'settings.bands_from_masterdata_hint', 'lsl.bands.own_hint',
        'lsl.bands.relative_own', 'lsl.bands.error_UNKNOWN_BAND']) {
        if (!lookup(data, key)) missing.push(`${language}: ${key}`)
      }
    }
    expect(missing).toEqual([])
    expect(read('src', 'views', 'admin', 'SystemSettingsView.vue')).toContain('bands_from_masterdata')
    expect(read('src', 'views', 'masterdata', 'FrequencyBandView.vue')).toContain("loadBands('frequency-bands/in-use/')")
    for (const file of [['views', 'session', 'StudyAnalysisView.vue'], ['views', 'analysis', 'AnalysisBuilderView.vue'], ['components', 'domain', 'lsl', 'XdfViewerModal.vue']]) {
      expect(read('src', ...file), file.at(-1)).toContain('useBands')
    }
  })
})

function runAddon (file, input) {
  const code = read('src', 'addons', 'analysis', file)
  const scripts = [...code.matchAll(/<script(?![^>]*application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).join('\n')
  let handler = null
  new Function('eeg', scripts)({ analysis (fn) { handler = fn }, log () {} })
  return JSON.parse(JSON.stringify(handler(JSON.parse(JSON.stringify(input)))))
}

describe('an add-on with its own chart (iteration 44)', () => {
  it('only numbers and short texts get through, in the form the chart component draws', () => {
    const { chart } = readAddonChart({ kind: 'BAR', title: 'Kraft', x: [0, 0.5, 'Ende'], xLabel: 'Zeit (s)', yLabel: 'N',
      series: [{ label: 'links', values: [1, '2', Infinity, 9] }, { label: 'leer', values: ['a'] }, { values: [null, 4, 5] }] })
    expect(chart).toEqual({ kind: 'bar', title: 'Kraft', labels: ['0', '0.5', 'Ende'],
      datasets: [{ label: 'links', data: [1, null, null] }, { label: '', data: [null, 4, 5] }], xTitle: 'Zeit (s)', yTitle: 'N' })
    expect(readAddonChart(chart).chart).toEqual(chart)
    expect(readAddonChart({ x: [1], series: [{ values: [1] }] }).chart.kind).toBe('line')
    expect(readAddonChart({ x: [1, 2], series: Array.from({ length: 12 }, () => ({ values: [1, 2] })) }).chart.datasets).toHaveLength(MAX_CHART_SERIES)
    expect(readAddonChart({ x: new Array(MAX_CHART_POINTS + 1).fill(0), series: [{ values: [1] }] }))
      .toEqual({ problem: 'too_long', params: { n: MAX_CHART_POINTS + 1, max: MAX_CHART_POINTS } })
    for (const nonsense of ['x', null, [], { x: [] }, { x: [1] }, { x: [1], series: [{ values: ['a'] }] }, { x: [1], series: 'no' }]) {
      expect(readAddonChart(nonsense).problem, JSON.stringify(nonsense)).toBe('invalid')
    }
  })

  it('a chart that cannot be drawn never stops the table - it is only named', () => {
    const fine = readAddonResult({ rows: [{ a: 1 }], chart: { x: ['a'], series: [{ label: 's', values: [1] }] } })
    expect(fine.chart.datasets[0].data).toEqual([1])
    expect(fine.warnings).toEqual([])
    const broken = readAddonResult({ rows: [{ a: 1 }], warnings: ['Hinweis'], chart: { x: [] } })
    expect(broken.table.rows).toEqual([{ a: 1 }])
    expect(broken.chart).toBeUndefined()
    expect(broken.warnings).toEqual(['Hinweis', { code: 'addon_chart_invalid', params: {} }])
    expect(readAddonResult({ rows: [{ a: 1 }] }).chart).toBeUndefined()
    for (const language of ['de', 'en']) {
      for (const key of ['builder.warnings.addon_chart_invalid', 'builder.warnings.addon_chart_too_long', 'builder.addons.example_newer',
        'builder.addons.example_update', 'builder.addons.example_updated']) {
        expect(lookup(locale(language), key), `${language}: ${key}`).toBeTruthy()
      }
    }
  })

  it('the LabChart example brings the curve of the first file - thinned out, peaks kept', () => {
    const checked = checkAnalysisAddon(read('src', 'addons', 'analysis', 'labchart-text.html'))
    expect([checked.ok, checked.manifest.version, checked.manifest.settings.map(s => s.key)]).toEqual([true, '2', ['sections', 'channels', 'skip_s', 'curve']])
    const text = read('src', 'addons', 'analysis', 'labchart-example.txt')
    const files = [{ name: 'a.txt', text }, { name: 'b.txt', text }]
    const first = readAddonResult(runAddon('labchart-text.html', { files, settings: {} }), 5000)
    expect(first.table.rows.length).toBe(24)
    expect([first.chart.kind, first.chart.title, first.chart.xTitle, first.chart.datasets.length]).toEqual(['line', 'a.txt', 'Zeit (s)', 1])
    expect(first.chart.labels.length <= 1000 && first.chart.labels.length > 10).toBe(true)
    const all = readAddonResult(runAddon('labchart-text.html', { files, settings: { curve: 'alle Kanäle (höchstens 6)' } }), 5000)
    expect(all.chart.datasets.length).toBe(3)
    expect(readAddonResult(runAddon('labchart-text.html', { files, settings: { curve: 'keine' } }), 5000).chart).toBeUndefined()
    const lines = ['Interval=\t0,001 s', 'ChannelTitle=\tEMG', 'Range=\t10 mV']
    for (let i = 0; i < 5000; i++) lines.push(`${(i / 1000).toFixed(3)}\t${i === 2500 ? '-9' : '0,1'}`)
    const peak = readAddonResult(runAddon('labchart-text.html', { files: [{ name: 'p.txt', text: lines.join('\n') }], settings: {} }), 5000)
    expect(peak.chart.labels.length).toBe(1000)
    expect(Math.min(...peak.chart.datasets[0].data)).toBe(-9)
    expect(peak.chart.datasets[0].label).toBe('EMG (mV)')
  })

  it('the AI template tells an AI how to ask for a chart, in both languages', () => {
    const template = read('src', 'addons', 'analysisTemplate.js')
    expect(template).toMatch(/chart: \{ kind: "line" oder "bar"[^\n]*zeichnet NIE selbst/)
    expect(template).toMatch(/chart: \{ kind: "line" or "bar"[^\n]*NEVER draws itself/)
    expect(read('..', 'docs', 'addons.md')).toMatch(/chart/)
  })
})

describe('the presentation add-on editor takes the wish in the app (iteration 44)', () => {
  it('wish field, three examples and the texts in both languages; the template carries the wish', () => {
    const editor = read('src', 'components', 'domain', 'addon', 'AddonComponentEditor.vue')
    expect(editor).toContain('data-testid="addon-wish"')
    expect(editor).toContain("buildAiTemplate(wishGiven.value ? wish.value : '', locale.value)")
    for (const language of ['de', 'en']) {
      const texts = lookup(locale(language), 'addons.editor')
      for (const key of ['ai_step_wish', 'ai_step_copy', 'ai_step_paste', 'ai_step_test', 'wish_label', 'wish_placeholder', 'wish_examples',
        'wish_in_template', 'wish_missing', 'wish_privacy']) {
        expect(texts[key], `${language}: ${key}`).toBeTruthy()
      }
      expect(Object.keys(texts.wishes)).toEqual(['1', '2', '3'])
      for (const example of Object.values(texts.wishes)) expect(example.text.length > 100 && Boolean(example.label)).toBe(true)
    }
    expect(read('src', 'addons', 'aiTemplate.js')).toMatch(/String\(wish \|\| ''\)\.trim\(\) \|\| AI_WISH_PLACEHOLDER/)
  })
})

describe('sample media for the learning path (iteration 45)', () => {
  it('the tone is a real WAV file: header, length, quiet at both ends', () => {
    const bytes = toneWav({ seconds: 0.5, hz: 440, rate: 8000 })
    const view = new DataView(bytes.buffer)
    const text = (offset) => String.fromCharCode(...bytes.slice(offset, offset + 4))
    expect([text(0), text(8), text(12), text(36)]).toEqual(['RIFF', 'WAVE', 'fmt ', 'data'])
    expect([bytes.length, view.getUint32(4, true), view.getUint32(40, true)]).toEqual([44 + 8000, 36 + 8000, 8000])
    expect([view.getUint16(20, true), view.getUint16(22, true), view.getUint32(24, true), view.getUint16(34, true)]).toEqual([1, 1, 8000, 16])
    const sample = (i) => view.getInt16(44 + i * 2, true)
    expect([sample(0), sample(3999)]).toEqual([0, 0])
    const loudest = Math.max(...Array.from({ length: 4000 }, (_, i) => Math.abs(sample(i))))
    expect(loudest > 12000 && loudest < 14000).toBe(true)
    expect(toneWav().length).toBe(44 + 22050 * 2)
    expect([SAMPLE_TONE_NAME, SAMPLE_PICTURE_NAME]).toEqual(['beispielton.wav', 'beispielbild.png'])
  })

  it('the picture is drawn with simple shapes and the given word', () => {
    const calls = []
    const context = new Proxy({}, { get: (target, name) => (name in target ? target[name] : (...args) => calls.push([name, ...args])), set: (target, name, value) => { target[name] = value; return true } })
    drawSamplePicture(context, 800, 600, 'Beispielbild')
    expect(calls.filter(call => call[0] === 'fillRect').length).toBe(2)
    expect(calls.some(call => call[0] === 'arc')).toBe(true)
    expect(calls.find(call => call[0] === 'fillText').slice(1, 2)).toEqual(['Beispielbild'])
    calls.length = 0
    drawSamplePicture(context, 800, 600)
    expect(calls.some(call => call[0] === 'fillText')).toBe(false)
  })

  it('the tour "create a stimulus" practises a picture as well, with its texts in both languages; the form offers the samples', () => {
    const tour = TOURS.find(entry => entry.id === 'build_stimulus')
    expect(tour.steps.map(step => step.key)).toEqual(['intro', 'add', 'fill', 'add_picture', 'picture', 'done'])
    expect(Boolean(tour.steps[3].waitFor && tour.steps[4].waitFor?.gone)).toBe(true)
    for (const language of ['de', 'en']) {
      const data = locale(language)
      const keys = [...tour.steps.flatMap(step => Object.values(stepKeys('build_stimulus', step))), 'views.stimulus.sample_picture',
        'views.stimulus.sample_tone', 'views.stimulus.sample_hint', 'views.stimulus.sample_word']
      for (const key of keys) expect(lookup(data, key), `${language}: ${key}`).toBeTruthy()
    }
    const form = read('src', 'views', 'stimuli', 'StimulusView.vue')
    expect(form).toContain('data-testid="stimulus-sample"')
    expect(form).toContain("SAMPLE_TYPES = ['IMAGE', 'AUDIO']")
  })
})
