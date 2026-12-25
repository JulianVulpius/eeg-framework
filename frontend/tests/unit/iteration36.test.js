import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { fingerprint } from '@/utils/addonRunner'
import { readAddonResult } from '@/utils/addonResults'
import { addonSettings, checkAnalysisAddon } from '@/utils/analysisAddons'
import { SOURCE_KINDS, runSteps, newStep } from '@/utils/analysisBuilder'
import { TEMPLATES } from '@/utils/analysisExamples'
import { TOURS, stepKeys } from '@/utils/tours'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const read = (...parts) => fs.readFileSync(path.resolve(HERE, '..', '..', ...parts), 'utf8')
const locale = (name) => JSON.parse(read('src', 'locales', `${name}.json`))
const lookup = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)
const LABCHART = read('src', 'addons', 'analysis', 'labchart-text.html')
const PERCENT = read('src', 'addons', 'analysis', 'percent-of-max.html')

async function runFile (code, input) {
  let handler = null
  const scripts = [...code.matchAll(/<script(?![^>]*application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).join('\n')
  new Function('eeg', scripts)({ analysis (fn) { handler = fn }, log () {} })
  return handler(JSON.parse(JSON.stringify(input)))
}

describe('the check of an add-on file (iteration 36)', () => {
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

  it('a column setting must name a column of the table above', () => {
    const { manifest } = checkAnalysisAddon(PERCENT)
    const table = { columns: [{ key: 'max', type: 'number' }, { key: 'file', type: 'text' }], rows: [] }
    expect(addonSettings(manifest, { value: 'file' }, table).missing).toEqual(['Welche Spalte?'])
    expect(addonSettings(manifest, { value: 'max', per: 'file' }, table)).toEqual({ settings: { value: 'max', per: 'file', name: '% vom Maximum' }, missing: [] })
  })
})

describe('the table an add-on gives back (iteration 36)', () => {
  it('only its columns, numbers as numbers, a row limit', () => {
    const read = readAddonResult({ rows: [{ a: 1, b: 'x', c: { d: 1 } }, { a: Infinity, b: 2 }], warnings: ['Achtung'] })
    expect(read.table.columns.map(c => [c.key, c.type])).toEqual([['a', 'number'], ['b', 'text'], ['c', 'text']])
    expect(read.table.rows[1].a).toBe(null)
    expect(read.warnings).toEqual(['Achtung'])
    expect(readAddonResult({ columns: [] }).error.code).toBe('addon_no_table')
    expect(readAddonResult({ rows: [{}, {}, {}] }, 2).error.code).toBe('addon_too_many_rows')
    expect(fingerprint({ a: 1 })).toBe(fingerprint({ a: 1 }))
  })

  it('an add-on step that still runs lets the blocks below wait', () => {
    const table = { columns: [{ key: 'a', label: 'a', type: 'number' }], rows: [{ a: 1 }] }
    const steps = [newStep('source'), { ...newStep('addon'), addon: '1' }, { ...newStep('sort'), column: 'a' }]
    const results = runSteps(table, steps, () => ({ pending: true }))
    expect([results[1].pending, results[2].skipped]).toEqual([true, true])
  })
})

describe('the example add-ons really run (iteration 36)', () => {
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

  it('Prozent vom Maximum: per group, empty stays empty', async () => {
    const table = { columns: [{ key: 'who', label: 'who', type: 'text' }, { key: 'v', label: 'v', type: 'number' }],
      rows: [{ who: 'A', v: 50 }, { who: 'A', v: 100 }, { who: 'B', v: 20 }, { who: 'B', v: null }] }
    const result = await runFile(PERCENT, { table, settings: { value: 'v', per: 'who', name: '% MVC' } })
    expect(result.rows.map(r => r.pct_max)).toEqual([50, 100, 100, null])
    expect(result.columns.at(-1)).toEqual({ key: 'pct_max', label: '% MVC', type: 'number' })
  })
})

describe('texts and the way (iteration 36)', () => {
  it('the add-on source, the LabChart template and every new text in German and English', () => {
    expect(SOURCE_KINDS).toContain('addon')
    expect(TEMPLATES.some(t => t.id === 'labchart')).toBe(true)
    const tour = TOURS.find(t => t.id === 'builder')
    expect(tour.steps.some(s => s.key === 'addons')).toBe(true)
    const missing = []
    for (const lang of ['de', 'en']) {
      const data = locale(lang)
      const keys = ['builder.addons.title', 'builder.addons.intro', 'builder.addons.kinds.source', 'builder.addons.kinds.step',
        'builder.source.kinds.addon', 'builder.source.kinds_help.addon', 'builder.templates.labchart.title',
        ...Object.values(stepKeys('builder', { key: 'addons' })),
        ...['addon_missing', 'addon_choose', 'addon_failed', 'addon_timeout', 'addon_no_table', 'addon_too_many_rows'].map(c => `builder.errors.${c}`),
        ...['manifest_missing', 'kind_invalid', 'no_analysis_call'].map(c => `builder.addon_check.${c}`)]
      for (const key of keys) if (!lookup(data, key)) missing.push(`${lang}: ${key}`)
    }
    expect(missing).toEqual([])
  })
})
