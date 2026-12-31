import { describe, expect, it } from 'vitest'
import { addonIn } from '@/addons/inLanguage'
import { MAX_CHART_POINTS, MAX_CHART_SERIES, readAddonChart, readAddonResult } from '@/utils/addons/addonResults'
import { fingerprint } from '@/utils/addons/addonRunner'
import { analysisAddonText } from '@/utils/addons/addons'
import { addonSettings, checkAnalysisAddon } from '@/utils/addons/analysisAddons'
import { applyStep, MAX_UNPACK_ROWS, newStep, runSteps } from '@/utils/analysis'
import { stepSettings } from '@/utils/analysis/reportSettings'
import { locale, lookup, read } from '../support.js'

const LABCHART = read('frontend/src/addons/analysis/labchart-text.html')
const PERCENT = read('frontend/src/addons/analysis/percent-of-max.html')
async function runFile (code, input) {
  let handler = null
  const scripts = [...code.matchAll(/<script(?![^>]*application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).join('\n')
  new Function('eeg', scripts)({ analysis (fn) { handler = fn }, log () {} })
  return handler(JSON.parse(JSON.stringify(input)))
}

describe('the check of an add-on file', () => {
  it('the examples pass without notes; kind, accept and column settings are read', () => {
    const labchart = checkAnalysisAddon(LABCHART)
    expect([labchart.ok, labchart.manifest.kind, labchart.manifest.accept, labchart.notes]).toEqual([true, 'source', '.txt', []])
    const percent = checkAnalysisAddon(PERCENT)
    expect(percent.manifest.settings.map(s => s.type)).toEqual(['column', 'column', 'text'])
  })

  it('refuses what cannot run, notes what the frame blocks', () => {
    expect(checkAnalysisAddon(PERCENT.replace('eeg-analysis', 'eeg-addon')).error.code).toBe('manifest_missing')
    expect(checkAnalysisAddon(PERCENT.replace('"step"', '"magic"')).error.code).toBe('kind_invalid')
    expect(checkAnalysisAddon(PERCENT.replace('eeg.analysis(', 'eeg.complete(')).error.code).toBe('no_analysis_call')
    expect(checkAnalysisAddon(PERCENT.replace('var table = input.table', 'fetch("x"); var table = input.table')).notes.map(n => n.code)).toEqual(['network_used'])
  })

  it('says every problem and every hint in words, a corrected start value too', () => {
    const words = locale('de')
    const te = (key) => typeof lookup(words, key) === 'string'
    const texts = ['network_used', 'code_empty', 'setting_default_fixed'].map(code => analysisAddonText({ code }, key => key, te))
    expect(texts).toEqual(['builder.addon_check.network_used', 'addons.error.code_empty', 'addons.note.setting_default_fixed'])
    expect(analysisAddonText({ code: 'something_new' }, key => key, te)).toBe('something_new')
  })

  it('a column setting must name a column of the table above', () => {
    const { manifest } = checkAnalysisAddon(PERCENT)
    const table = { columns: [{ key: 'max', type: 'number' }, { key: 'file', type: 'text' }], rows: [] }
    expect(addonSettings(manifest, { value: 'file' }, table).missing).toEqual(['Welche Spalte?'])
    expect(addonSettings(manifest, { value: 'max', per: 'file' }, table)).toEqual({ settings: { value: 'max', per: 'file', name: '% vom Maximum' }, missing: [] })
  })
})

describe('the table an add-on gives back', () => {
  it('only its columns, numbers as numbers, a row limit', () => {
    const read = readAddonResult({ rows: [{ a: 1, b: 'x', c: { d: 1 } }, { a: Infinity, b: 2 }], warnings: ['Achtung'] })
    expect(read.table.columns.map(c => [c.key, c.type])).toEqual([['a', 'number'], ['b', 'text'], ['c', 'text']])
    expect(read.table.rows[1].a).toBe(null)
    expect(read.warnings).toEqual(['Achtung'])
    expect(readAddonResult({ columns: [] }).error.code).toBe('addon_no_table')
    expect(readAddonResult({ rows: [{}, {}, {}] }, 2).error.code).toBe('addon_too_many_rows')
    expect(fingerprint({ a: 1 })).toBe(fingerprint({ a: 1 }))
  })

  it('a column it passes on keeps the translated name, a renamed or new one does not', () => {
    const known = [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject' }, { key: 'group', label: 'group', labelKey: 'builder.columns.group' }]
    const columns = [{ key: 'subject' }, { key: 'group', label: 'Gruppe' }, { key: 'pct' }]
    const { table } = readAddonResult({ columns, rows: [{ subject: 'S1', group: 'A', pct: 1 }] }, undefined, known)
    expect(table.columns.map(column => column.labelKey)).toEqual(['builder.columns.subject', undefined, undefined])
  })

  it('an add-on step that still runs lets the blocks below wait', () => {
    const table = { columns: [{ key: 'a', label: 'a', type: 'number' }], rows: [{ a: 1 }] }
    const steps = [newStep('source'), { ...newStep('addon'), addon: '1' }, { ...newStep('sort'), column: 'a' }]
    const results = runSteps(table, steps, () => ({ pending: true }))
    expect([results[1].pending, results[2].skipped]).toEqual([true, true])
  })
})

describe('the example add-ons really run', () => {
  const header = (time) => ['Interval=\t0,01 s', `ExcelDateTime=\t4,63e+04\t23.11.2026 12:${time}:00`, 'TimeFormat=\tStartOfFile',
    'ChannelTitle=\tBio Amp\tGrip Force', 'Range=\t10,000 mV\t1000,0 mV', 'UnitName=\t*\tN']
  const file = [...header('35'), '0,\t0,1\t0', '0,01\t0,2\t5', '0,02\t-0,2\t10\t#2 Max links', '0,03\t0,4\t400,5', '0,04\t-0,4\t20',
    ...header('36'), '10,\t0,1\t1', '10,01\t0,3\t300,25\t#2 Max rechts', '10,02\t-0,3\t2'].join('\r\n')

  it('LabChart-Text einlesen: blocks, comments, units, decimal comma', async () => {
    const result = await runFile(LABCHART, { files: [{ name: 'JV.txt', text: file }], settings: { sections: 'Blöcke und Kommentare', channels: 'Grip Force' } })
    expect(result.rows.map(r => [r.block, r.section, r.comment, r.max])).toEqual([[1, 1, '', 5], [1, 2, 'Max links', 400.5], [2, 3, '', 1], [2, 4, 'Max rechts', 300.25]])
    expect(result.rows[1].unit).toBe('N')
    const blocks = await runFile(LABCHART, { files: [{ name: 'JV.txt', text: file }], settings: { sections: 'nur Blöcke', channels: '' } })
    expect(blocks.rows.filter(r => r.channel === 'Bio Amp').map(r => [r.block, r.comment, r.unit])).toEqual([[1, 'Max links', 'mV'], [2, 'Max rechts', 'mV']])
    expect(readAddonResult(blocks).table.columns.find(c => c.key === 'rms').type).toBe('number')
    const empty = await runFile(LABCHART, { files: [{ name: 'leer.txt', text: 'nichts' }], settings: {} })
    expect(empty.warnings.length).toBe(1)
  })

  it('percent of the maximum: per group, empty stays empty', async () => {
    const table = { columns: [{ key: 'who', label: 'who', type: 'text' }, { key: 'v', label: 'v', type: 'number' }],
      rows: [{ who: 'A', v: 50 }, { who: 'A', v: 100 }, { who: 'B', v: 20 }, { who: 'B', v: null }] }
    const result = await runFile(PERCENT, { table, settings: { value: 'v', per: 'who', name: '% MVC' } })
    expect(result.rows.map(r => r.pct_max)).toEqual([50, 100, 100, null])
    expect(result.columns.at(-1)).toEqual({ key: 'pct_max', label: '% MVC', type: 'number' })
  })
})

function runAddon (file, input, language = 'de') {
  const code = addonIn(read(`frontend/src/addons/analysis/${file}`), language)
  const scripts = [...code.matchAll(/<script(?![^>]*application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).join('\n')
  let handler = null
  new Function('eeg', scripts)({ analysis (fn) { handler = fn }, log () {} })
  return JSON.parse(JSON.stringify(handler(JSON.parse(JSON.stringify(input)))))
}

describe('an add-on with its own chart', () => {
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
    const checked = checkAnalysisAddon(read('frontend/src/addons/analysis/labchart-text.html'))
    expect([checked.ok, checked.manifest.version, checked.manifest.settings.map(s => s.key)]).toEqual([true, '2', ['sections', 'channels', 'skip_s', 'curve']])
    const text = read('frontend/src/addons/analysis/labchart-example.txt')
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

  it('in English: the same rows for every choice, English names of the columns', () => {
    const files = [{ name: 'a.txt', text: read('frontend/src/addons/analysis/labchart-example.txt') }]
    const choicesIn = (language) => checkAnalysisAddon(addonIn(LABCHART, language)).manifest.settings.filter(setting => setting.type === 'choice')
    const [english, german] = ['en', 'de'].map(choicesIn)
    for (const [place, { key, options }] of german.entries()) {
      for (const [index, option] of options.entries()) {
        const inGerman = runAddon('labchart-text.html', { files, settings: { [key]: option } })
        const inEnglish = runAddon('labchart-text.html', { files, settings: { [key]: english[place].options[index] } }, 'en')
        expect(inEnglish.rows, option).toEqual(inGerman.rows)
        expect(inEnglish.chart?.series, option).toEqual(inGerman.chart?.series)
      }
    }
    const { columns, chart } = runAddon('labchart-text.html', { files, settings: {} }, 'en')
    expect(columns.map(column => column.label)).toEqual(['File', 'Block', 'Section', 'Comment', 'from (s)', 'to (s)', 'Duration (s)', 'Channel', 'Unit', 'Values', 'Mean',
      'RMS', 'Maximum', 'Minimum'])
    expect(chart.xLabel).toBe('Time (s)')
    const table = { columns: [{ key: 'v', label: 'v', type: 'number' }], rows: [{ v: 50 }, { v: 200 }] }
    const percent = runAddon('percent-of-max.html', { table, settings: { value: 'v' } }, 'en')
    expect([percent.columns.at(-1).label, percent.rows.map(row => row.pct_max)]).toEqual(['% of the maximum', [25, 100]])
    expect(() => runAddon('percent-of-max.html', { table, settings: {} }, 'en')).toThrow('Please choose a column at “Which column?”.')
  })
})

const keys = (table) => table.columns.map(column => column.key)
const text = (key, label = key) => ({ key, label, type: 'text' })
const number = (key, label = key) => ({ key, label, type: 'number' })
const keyStep = (type, fields) => ({ ...newStep(type), id: 'k', ...fields })

describe('the single values of an add-on become rows', () => {
  const entries = [{ stimulus: 'Lied A', rating: 7, rank: 2, known: true }, { stimulus: 'Lied B', rating: 4, rank: 1, extra: { a: 1 } }]
  const table = {
    columns: [text('subject'), text('list', 'Reize: Einzelwerte'), number('age', 'Alter')],
    rows: [{ subject: 'P1', list: JSON.stringify(entries), age: 30 }, { subject: 'P2', list: '', age: 40 }, { subject: 'P3', list: 'kaputt', age: 50 },
      { subject: 'P4', list: [3, '5'], age: 60 }]
  }

  it('one row per entry, a column per field; nothing saved is left out silently, no list is named', () => {
    const result = applyStep(table, keyStep('reshape', { kind: 'unpack', value: 'list' }))
    expect(keys(result.table)).toEqual(['subject', 'age', 'u_k_nr', 'u_k_stimulus', 'u_k_rating', 'u_k_rank', 'u_k_known', 'u_k_extra', 'u_k_value'])
    expect(result.table.columns.slice(2).map(column => column.type)).toEqual(['number', 'text', 'number', 'number', 'number', 'text', 'number'])
    expect(result.table.columns[3].label).toBe('stimulus')
    expect(result.table.rows).toEqual([
      { subject: 'P1', age: 30, u_k_nr: 1, u_k_stimulus: 'Lied A', u_k_rating: 7, u_k_rank: 2, u_k_known: 1, u_k_extra: null, u_k_value: null },
      { subject: 'P1', age: 30, u_k_nr: 2, u_k_stimulus: 'Lied B', u_k_rating: 4, u_k_rank: 1, u_k_known: null, u_k_extra: '{"a":1}', u_k_value: null },
      { subject: 'P4', age: 60, u_k_nr: 1, u_k_stimulus: null, u_k_rating: null, u_k_rank: null, u_k_known: null, u_k_extra: null, u_k_value: 3 },
      { subject: 'P4', age: 60, u_k_nr: 2, u_k_stimulus: null, u_k_rating: null, u_k_rank: null, u_k_known: null, u_k_extra: null, u_k_value: 5 }
    ])
    expect(result.warnings).toEqual([{ code: 'unpack_skipped', params: { n: 1 } }])
    expect(applyStep(table, keyStep('reshape', { kind: 'unpack', value: 'subject' })).error.code).toBe('unpack_no_list')
    expect(applyStep(table, keyStep('reshape', { kind: 'unpack', value: '' })).error.code).toBe('choose_column')
    const huge = { columns: [text('list')], rows: [{ list: JSON.stringify(Array.from({ length: MAX_UNPACK_ROWS + 1 }, () => 1)) }] }
    expect(applyStep(huge, keyStep('reshape', { kind: 'unpack', value: 'list' })).error).toEqual({ code: 'unpack_too_many', params: { n: 50001, max: 50000 } })
  })

  it('from there to the agreement per person: rank and rating of every stimulus', () => {
    const people = { columns: [text('subject'), text('list')], rows: ['P1', 'P2'].map((subject, p) => ({ subject,
      list: JSON.stringify([1, 2, 3, 4, 5].map(i => ({ stimulus: `S${i}`, rank: i, rating: p ? i : 10 - 2 * i }))) })) }
    const results = runSteps(people, [newStep('source'), keyStep('reshape', { kind: 'unpack', value: 'list' }),
      { ...newStep('summarize'), by: ['subject'], value: 'u_k_rank', with: 'u_k_rating' }])
    expect(results[2].table.rows.map(row => [row.subject, row.n, row.rho, row.tau])).toEqual([['P1', 5, -1, -1], ['P2', 5, 1, 1]])
    expect(stepSettings({ type: 'reshape', kind: 'unpack', value: 'list' }, { t: (key) => key, column: () => '', above: () => 'Reize: Einzelwerte' }))
      .toEqual(['builder.reshape.kind: builder.reshape.kinds.unpack', 'builder.reshape.list: Reize: Einzelwerte'])
  })
})
