import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import {
  BLOCK_TYPES, COMPUTE_KINDS, FILTER_OPS, SOURCE_KINDS, answersTable, applyStep, biosignalTable, chartData, describe as summary, newStep, runSteps, sourceParams,
  toNumber
} from '@/utils/analysisBuilder'
import { TEMPLATES, templateSteps } from '@/utils/analysisExamples'
import { tableToCsv } from '@/utils/csv'
import { LEARNING_PATH, TOURS, stepKeys } from '@/utils/tours'
import { menuRoutes } from './menuPages'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const read = (...parts) => fs.readFileSync(path.resolve(HERE, '..', '..', ...parts), 'utf8')
const locale = (name) => JSON.parse(read('src', 'locales', `${name}.json`))
const lookup = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)

const TABLE = {
  columns: [{ key: 'subject', label: 'subject', type: 'text' }, { key: 'group', label: 'group', type: 'text' },
    { key: 'a1', label: 'Müdigkeit', type: 'number' }, { key: 'a2', label: 'Schlaf', type: 'number' },
    { key: 'a3', label: 'Stimmung', type: 'text' }],
  rows: [
    { subject: 'S1', group: 'A', a1: 2, a2: 7, a3: 'gut' },
    { subject: 'S2', group: 'A', a1: 4, a2: 5, a3: 'mittel' },
    { subject: 'S3', group: 'B', a1: 5, a2: null, a3: 'schlecht' }
  ]
}
const step = (type, fields) => ({ ...newStep(type), ...fields })

describe('the building blocks (iteration 35)', () => {
  it('describe and toNumber work like the server (services/stats.py)', () => {
    expect([toNumber('2,5'), toNumber(' 3 '), toNumber('abc'), toNumber(''), toNumber(true)]).toEqual([2.5, 3, null, null, null])
    const s = summary([2, 4, '6', null, 'x'])
    expect([s.n, s.mean, s.median, s.min, s.max]).toEqual([3, 4, 4, 2, 6])
    expect(s.sd).toBe(2)
    expect(summary([]).mean).toBe(null)
  })

  it('filter keeps the rows of a condition - numbers as numbers, text without case', () => {
    const rows = (fields) => applyStep(TABLE, step('filter', fields)).table.rows.map(r => r.subject)
    expect(rows({ column: 'a1', op: 'ge', value: '4' })).toEqual(['S2', 'S3'])
    expect(rows({ column: 'group', op: 'eq', value: 'a' })).toEqual(['S1', 'S2'])
    expect(rows({ column: 'a2', op: 'empty' })).toEqual(['S3'])
    expect(rows({ column: 'a3', op: 'contains', value: 'TT' })).toEqual(['S2'])
    expect(applyStep(TABLE, step('filter', { column: '' })).error.code).toBe('choose_column')
    expect(applyStep(TABLE, step('filter', { column: 'gone', op: 'eq', value: 1 })).error.code).toBe('column_gone')
    expect(applyStep(TABLE, step('filter', { column: 'a1', op: 'eq', value: '' })).error.code).toBe('enter_value')
  })

  it('compute adds a column; a missing value leaves it empty', () => {
    const mean = applyStep(TABLE, step('compute', { kind: 'mean', columns: ['a1', 'a2'] })).table
    const key = mean.columns.at(-1).key
    expect(mean.rows.map(r => r[key])).toEqual([4.5, 4.5, null])
    const difference = applyStep(TABLE, step('compute', { kind: 'difference', columns: ['a2', 'a1'], name: 'Schlaf minus Müdigkeit' })).table
    expect(difference.columns.at(-1).label).toBe('Schlaf minus Müdigkeit')
    expect(difference.rows.map(r => r[difference.columns.at(-1).key])).toEqual([5, 1, null])
    const reverse = applyStep(TABLE, step('compute', { kind: 'reverse', columns: ['a1'], low: 1, high: 5 })).table
    expect(reverse.rows.map(r => r[reverse.columns.at(-1).key])).toEqual([4, 2, 1])
    expect(applyStep(TABLE, step('compute', { kind: 'mean', columns: ['a3'] })).error.code).toBe('not_a_number')
    expect(applyStep(TABLE, step('compute', { kind: 'ratio', columns: ['a1'] })).error.code).toBe('choose_two_columns')
    expect(applyStep(TABLE, step('compute', { kind: 'reverse', columns: ['a1'], low: 5, high: 1 })).error.code).toBe('scale_range')
  })

  it('summarize gives n, mean, SD ... per group, or only counts', () => {
    const table = applyStep(TABLE, step('summarize', { by: ['group'], value: 'a1' })).table
    expect(table.columns.map(c => c.key)).toEqual(['group', 'n', 'mean', 'sd', 'se', 'median', 'min', 'max'])
    expect(table.rows.map(r => [r.group, r.n, r.mean])).toEqual([['A', 2, 3], ['B', 1, 5]])
    expect(applyStep(TABLE, step('summarize', { by: ['group'], count: true })).table.rows.map(r => r.n)).toEqual([2, 1])
    expect(applyStep(TABLE, step('summarize', { by: ['group'] })).error.code).toBe('choose_value')
  })

  it('sort puts empty fields last, columns keeps the chosen ones, chart averages equal categories', () => {
    expect(applyStep(TABLE, step('sort', { column: 'a2', direction: 'desc' })).table.rows.map(r => r.subject)).toEqual(['S1', 'S2', 'S3'])
    expect(applyStep(TABLE, step('columns', { keep: ['a1', 'subject'] })).table.columns.map(c => c.key)).toEqual(['subject', 'a1'])
    const chart = chartData(TABLE, { x: 'group', y: 'a1', series: '' })
    expect(chart.labels).toEqual(['A', 'B'])
    expect(chart.datasets[0].data).toEqual([3, 5])
  })

  it('a recipe runs from top to bottom; after an error the blocks below wait', () => {
    const steps = [newStep('source'), step('filter', { column: 'group', op: 'eq', value: 'A' }), step('summarize', { by: [] }),
      step('sort', { column: 'n' })]
    const results = runSteps(TABLE, steps)
    expect(results[1].table.rows.length).toBe(2)
    expect(results[2].error.code).toBe('choose_value')
    expect(results[3].skipped).toBe(true)
    expect(runSteps(null, steps).every(result => result.skipped)).toBe(true)
  })

  it('the data sources become tables, the CSV is ready for JASP', () => {
    const answers = answersTable({ columns: [{ key: 'group', label: 'group', type: 'text', base: true }, { key: 'a1', label: 'Alter', type: 'number', form: 'F' }], rows: [{ group: 'A', a1: 30 }] })
    expect(answers.columns[0].labelKey).toBe('builder.columns.group')
    const bio = biosignalTable({ rows: [{ subject: 'S1', group: 'A', phase_order: 1, phase: 'T1', label: 'Bild', condition: '', value: '71.5', segment: 1, start_s: 0, end_s: 5, session_id: 3, file: 'x.xdf' }] })
    expect(bio.rows[0].value).toBe(71.5)
    expect(sourceParams({ kind: 'eeg', event: '4', band: 'alpha', relative: true, channel: 2 })).toEqual({ event: '4', stream_type: 'EEG', channel: 2, measure: 'band', band: 'alpha', relative: 1 })
    const csv = tableToCsv({ columns: [{ key: 'a', label: 'Name; mit Semikolon' }, { key: 'b', label: 'Wert' }], rows: [{ a: 'x', b: 1 / 3 }] })
    expect(csv.startsWith('﻿"Name; mit Semikolon";Wert\r\n')).toBe(true)
    expect(csv).toContain('x;0,3333333333')
  })

  it('every template starts with the data source', () => {
    for (const template of TEMPLATES) {
      const steps = templateSteps(template.id)
      expect(steps[0].type, template.id).toBe('source')
      expect(new Set(steps.map(s => s.id)).size, template.id).toBe(steps.length)
    }
  })
})

describe('page, tours and texts (iteration 35)', () => {
  it('the builder is in the menu with its own help chapter, a tour of its page and one on the learning path', () => {
    expect(menuRoutes).toContain('/sessions/analysis/builder')
    expect(read('src', 'config', 'helpTopics.js')).toMatch(/'\/sessions\/analysis\/builder', '7a-analysebaukasten'/)
    expect(TOURS.find(t => t.id === 'builder').pages).toContain('/sessions/analysis/builder')
    expect(LEARNING_PATH).toContain('build_analysis')
    expect(TOURS.find(t => t.id === 'build_analysis').steps.some(s => s.waitFor)).toBe(true)
  })

  it('every text of the builder and its tours exists in German and English', () => {
    const missing = []
    for (const lang of ['de', 'en']) {
      const data = locale(lang)
      const keys = ['nav.analysis_builder', 'tour.learning_kinds.analyses',
        ...BLOCK_TYPES.flatMap(type => [`builder.blocks.${type}.title`, `builder.blocks.${type}.desc`]),
        ...SOURCE_KINDS.flatMap(kind => [`builder.source.kinds.${kind}`, `builder.source.kinds_help.${kind}`]),
        ...FILTER_OPS.map(op => `builder.filter.ops.${op}`), ...COMPUTE_KINDS.map(kind => `builder.compute.kinds.${kind}`),
        ...TEMPLATES.flatMap(t => [`builder.templates.${t.id}.title`, `builder.templates.${t.id}.desc`])]
      for (const id of ['builder', 'build_analysis']) {
        keys.push(`tour.${id}.title`, `tour.${id}.desc`)
        for (const s of TOURS.find(t => t.id === id).steps) keys.push(...Object.values(stepKeys(id, s)))
      }
      const errors = read('src', 'utils', 'analysisBuilder.js').match(/fail\('([a-z_]+)'/g).map(m => m.slice(6, -1))
      keys.push(...errors.map(code => `builder.errors.${code}`))
      for (const key of keys) if (!lookup(data, key)) missing.push(`${lang}: ${key}`)
    }
    expect(missing).toEqual([])
  })
})
