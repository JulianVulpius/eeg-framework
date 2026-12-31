import { describe, expect, it } from 'vitest'
import {
  applyStep, BLOCK_TYPES, CHART_KINDS, COMPUTE_KINDS, joinTables, newStep, PRACTICE_TABLES, RESHAPE_KINDS, runSteps,
  SOURCE_KINDS, TEST_KINDS
} from '@/utils/analysis'
import { DEMO_TEMPLATES, practiceTable, TEMPLATES, templateSteps } from '@/utils/analysis/analysisExamples'
import { locale, lookup } from '../support.js'

const near = (value, wanted, digits = 6) => Math.abs(value - wanted) < 0.5 * 10 ** -digits

describe('the example "join" and its practice data', () => {
  it('the practice tables are the same on every computer: 20 people, two groups, one row per person', () => {
    expect(SOURCE_KINDS).toContain('practice')
    expect(PRACTICE_TABLES.slice(0, 2)).toEqual(['answers', 'pulse'])
    const answers = practiceTable('answers')
    const pulse = practiceTable('pulse', { groups: ['Relaxation', 'Control'] })
    expect(answers.rows.length).toBe(20)
    expect(pulse.rows.length).toBe(20)
    expect(answers.columns.map(column => column.key)).toEqual(['subject', 'group', 'stress_before', 'stress_after', 'tired'])
    expect(pulse.columns.map(column => column.key)).toEqual(['subject', 'pulse_rest', 'pulse_task'])
    expect(new Set(answers.rows.map(row => row.subject)).size).toBe(20)
    expect(answers.rows.filter(row => row.group === 'Entspannung').length).toBe(10)
    expect(practiceTable('answers', { groups: ['Relaxation', 'Control'] }).rows[19].group).toBe('Control')
    expect(practiceTable('gibt es nicht').columns.length).toBe(5)
    for (const column of [...answers.columns, ...pulse.columns]) expect(Boolean(column.labelKey), column.key).toBe(true)
  })

  it('the blocks give the numbers a statistics program gives (SciPy: r = 0.7053, Welch t = -2.5994, df = 17.489, p = 0.01841)', () => {
    const steps = templateSteps('practice_join')
    expect(steps.map(step => step.type)).toEqual(['source', 'join', 'chart', 'chart', 'test'])
    expect(steps[1].id).toBe('practice')
    const results = runSteps(practiceTable('answers'), steps, { join: (step, table) => joinTables(table, practiceTable(step.practice), step) })
    expect(results[1].warnings).toEqual([{ code: 'join_matched', params: { matched: 20, total: 20 } }])
    expect(results[1].table.columns.map(column => column.key)).toEqual(['subject', 'group', 'stress_before', 'stress_after', 'tired', 'j_practice_pulse_rest',
      'j_practice_pulse_task'])
    expect(near(results[2].chart.fits[0].r, 0.7052919)).toBe(true)
    expect(results[3].chart.boxes.map(box => box.x)).toEqual(['Entspannung', 'Kontrolle'])
    expect(results[4].error.code).toBe('choose_column')
    const tested = applyStep(results[3].table, { ...steps[4], value: 'j_practice_pulse_task' })
    expect(near(tested.test.t, -2.5994395)).toBe(true)
    expect(near(tested.test.df, 17.4894131)).toBe(true)
    expect(near(tested.test.p, 0.0184083)).toBe(true)
    expect(tested.test.names).toEqual(['Entspannung', 'Kontrolle'])
    expect(tested.warnings).toEqual([])
    const relaxed = { ...results[1].table, rows: results[1].table.rows.filter(row => row.group === 'Entspannung') }
    const paired = applyStep(relaxed, { ...newStep('test'), kind: 'paired', first: 'stress_before', second: 'stress_after' })
    expect(near(paired.test.t, 9)).toBe(true)
    expect(paired.test.p < 0.001).toBe(true)
  })

  it('the example and its practice data have every text in both languages', () => {
    expect(TEMPLATES.map(template => template.id)).toContain('practice_join')
    const missing = []
    for (const language of ['de', 'en']) {
      const data = locale(language)
      const keys = ['builder.templates.practice_join.title', 'builder.templates.practice_join.desc',
        'builder.source.kinds.practice', 'builder.source.kinds_help.practice', 'builder.practice.which', 'builder.practice.warning',
        'builder.practice.groups.a', 'builder.practice.groups.b', ...PRACTICE_TABLES.map(name => `builder.practice.tables.${name}`),
        ...['stress_before', 'stress_after', 'tired', 'pulse_rest', 'pulse_task'].map(name => `builder.practice.columns.${name}`)]
      for (const key of keys) if (!lookup(data, key)) missing.push(`${language}: ${key}`)
    }
    expect(missing).toEqual([])
  })
})

const GERMAN = {}
const ENGLISH = {
  demoGroups: ['Training', 'Relaxation', 'Control'], conditions: ['Rest', 'Task', 'Recovery'], sexes: ['f', 'm'], yesNo: ['yes', 'no'],
  demoLabels: { score: 'Well-being (mean)' }
}
const runExample = (id, names) => {
  const steps = templateSteps(id, names)
  const source = practiceTable(steps[0].practice, names)
  const results = runSteps(source, steps, { join: (step, table) => joinTables(table, practiceTable(step.practice, names), step) })
  return { steps, results }
}

describe('the example study', () => {
  it('has thirty people in three groups and three conditions per person', () => {
    const people = practiceTable('demo')
    expect(PRACTICE_TABLES.includes('demo') && PRACTICE_TABLES.includes('demo_long')).toBe(true)
    expect(people.rows.length).toBe(30)
    expect(new Set(people.rows.map(row => row.group)).size).toBe(3)
    expect(people.rows.filter(row => row.q4 === null).length).toBe(1)
    expect(people.rows.filter(row => row.age === null).length).toBe(1)
    const measured = practiceTable('demo_long')
    expect(measured.rows.length).toBe(90)
    expect(measured.rows.filter(row => row.rt !== null).length).toBe(30)
    expect(new Set(measured.rows.map(row => row.subject)).size).toBe(30)
  })

  it('takes the words of the app\'s language', () => {
    const people = practiceTable('demo', ENGLISH)
    expect(new Set(people.rows.map(row => row.group))).toEqual(new Set(ENGLISH.demoGroups))
    expect(new Set(people.rows.map(row => row.coffee))).toEqual(new Set(ENGLISH.yesNo))
    expect(new Set(practiceTable('demo_long', ENGLISH).rows.map(row => row.condition))).toEqual(new Set(ENGLISH.conditions))
  })
})

describe('the five examples', () => {
  it('are offered as templates of their own group', () => {
    expect(DEMO_TEMPLATES.map(template => template.id)).toEqual(['demo_scale', 'demo_repeated', 'demo_relation', 'demo_task', 'demo_counts'])
    for (const template of DEMO_TEMPLATES) expect(TEMPLATES).toContain(template)
    expect(TEMPLATES.every(template => ['study', 'practice', 'demo'].includes(template.group))).toBe(true)
  })

  for (const [language, names] of [['German', GERMAN], ['English', ENGLISH]]) {
    it(`run every block without a problem (${language})`, () => {
      for (const template of DEMO_TEMPLATES) {
        const { steps, results } = runExample(template.id, names)
        results.forEach((result, index) => {
          const what = `${template.id} block ${index + 1} (${steps[index].type})`
          expect(result.error, what).toBeUndefined()
          expect(Boolean(result.table), what).toBe(true)
          expect((result.warnings || []).map(({ code }) => code).filter(code => /same_people|repeated/.test(code)), what).toEqual([])
        })
      }
    })
  }

  it('use every block, calculation, chart and test once (unpack needs an add-on list)', () => {
    const steps = DEMO_TEMPLATES.flatMap(template => templateSteps(template.id))
    const used = (type) => new Set(steps.filter(step => step.type === type).map(step => step.kind))
    expect(new Set(steps.map(step => step.type))).toEqual(new Set(['source', ...BLOCK_TYPES]))
    expect([...used('compute')].sort()).toEqual([...COMPUTE_KINDS].sort())
    expect([...used('chart')].sort()).toEqual([...CHART_KINDS].sort())
    expect([...used('test')].sort()).toEqual([...TEST_KINDS].sort())
    expect([...used('reshape')].sort()).toEqual(RESHAPE_KINDS.filter(kind => kind !== 'unpack').sort())
  })

  it('show what the numbers were made for', () => {
    const scale = runExample('demo_scale', GERMAN).results
    const cronbach = scale.find(result => result.test?.kind === 'cronbach').test
    expect(cronbach.alpha).toBeGreaterThan(0.7)
    const anova = scale.find(result => result.test?.kind === 'anova').test
    expect(anova.p).toBeLessThan(0.05)
    const repeated = runExample('demo_repeated', GERMAN).results
    const paired = repeated.find(result => result.test?.kind === 'paired').test
    expect(paired.difference).toBeGreaterThan(5)
    expect(paired.p).toBeLessThan(0.001)
    const task = runExample('demo_task', GERMAN).results
    expect(task[4].table.rows.length).toBe(28)
    const relation = runExample('demo_relation', GERMAN).results
    expect(relation.at(-1).table.rows.length).toBe(3)
  })
})
