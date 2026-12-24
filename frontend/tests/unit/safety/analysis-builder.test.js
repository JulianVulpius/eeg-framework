import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { SRC, read } from './support'

function builder () {
  const code = read(path.join(SRC, 'utils', 'analysisBuilder.js')).replace(/^export /gm, '')
  return new Function(`${code}\nreturn { applyStep, runSteps, newStep, describe }`)()
}

function runAddon (file, input) {
  const code = read(path.join(SRC, 'addons', 'analysis', file))
  const scripts = [...code.matchAll(/<script(?![^>]*application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).join('\n')
  let handler = null
  new Function('eeg', scripts)({ analysis (fn) { handler = fn }, log () {} })
  return handler(JSON.parse(JSON.stringify(input)))
}

const TABLE = {
  columns: [{ key: 'group', label: 'Gruppe', type: 'text' }, { key: 'a', label: 'A', type: 'number' }, { key: 'b', label: 'B', type: 'number' }],
  rows: [{ group: 'X', a: 2, b: 4 }, { group: 'X', a: 4, b: null }, { group: 'Y', a: 6, b: 8 }]
}

describe('analysis builder (safety net)', () => {
  const { applyStep, runSteps, newStep } = builder()
  const step = (type, fields) => ({ ...newStep(type), ...fields })

  it('a missing value leaves the new column empty', () => {
    const result = applyStep(TABLE, step('compute', { kind: 'mean', columns: ['a', 'b'] })).table
    const key = result.columns.at(-1).key
    expect(result.rows.map(row => row[key])).toEqual([3, null, 7])
  })

  it('summarize counts and averages per group', () => {
    const result = applyStep(TABLE, step('summarize', { by: ['group'], value: 'a' })).table
    expect(result.rows.map(row => [row.group, row.n, row.mean])).toEqual([['X', 2, 3], ['Y', 1, 6]])
  })

  it('a filter on numbers compares numbers, and the blocks below an error wait', () => {
    expect(applyStep(TABLE, step('filter', { column: 'a', op: 'gt', value: '3' })).table.rows.length).toBe(2)
    const results = runSteps(TABLE, [newStep('source'), step('filter', { column: '' }), step('sort', { column: 'a' })])
    expect([results[1].error.code, results[2].skipped]).toEqual(['choose_column', true])
  })

  it('the LabChart example reads blocks and comments', async () => {
    const head = ['Interval=\t0,01 s', 'ChannelTitle=\tGrip Force', 'UnitName=\tN']
    const text = [...head, '0,\t1', '0,01\t2\t#1 Max links', '0,02\t300,5', ...head, '5,\t1', '5,01\t250\t#1 Max rechts'].join('\r\n')
    const result = await runAddon('labchart-text.html', { files: [{ name: 'x.txt', text }], settings: { sections: 'Blöcke und Kommentare' } })
    expect(result.rows.map(row => [row.block, row.comment, row.max])).toEqual([[1, '', 1], [1, 'Max links', 300.5], [2, '', 1], [2, 'Max rechts', 250]])
  })

  it('the examples use every block, calculation, chart and test once (unpack needs an add-on list)', () => {
    const code = ['analysisBuilder.js', 'analysisExamples.js']
      .map(name => read(path.join(SRC, 'utils', name)).replace(/^import .*$/gm, '').replace(/^export /gm, '')).join('\n')
    const names = 'BLOCK_TYPES, CHART_KINDS, COMPUTE_KINDS, DEMO_TEMPLATES, RESHAPE_KINDS, TEST_KINDS, templateSteps'
    const { BLOCK_TYPES, CHART_KINDS, COMPUTE_KINDS, DEMO_TEMPLATES, RESHAPE_KINDS, TEST_KINDS, templateSteps } =
      new Function(`${code}\nreturn { ${names} }`)()
    const steps = DEMO_TEMPLATES.flatMap(template => templateSteps(template.id))
    const used = (type) => new Set(steps.filter(step => step.type === type).map(step => step.kind))
    expect(new Set(steps.map(step => step.type))).toEqual(new Set(['source', ...BLOCK_TYPES]))
    expect([...used('compute')].sort()).toEqual([...COMPUTE_KINDS].sort())
    expect([...used('chart')].sort()).toEqual([...CHART_KINDS].sort())
    expect([...used('test')].sort()).toEqual([...TEST_KINDS].sort())
    expect([...used('reshape')].sort()).toEqual(RESHAPE_KINDS.filter(kind => kind !== 'unpack').sort())
  })
})
