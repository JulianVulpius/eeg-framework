import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { ICONS } from '../../src/utils/icons.js'
import { PREFLIGHT_ICONS } from '../../src/utils/preflight.js'
import { BLOCK_TYPES, CHART_KINDS, COMPUTE_KINDS, PRACTICE_TABLES, RESHAPE_KINDS, TEST_KINDS, joinTables, runSteps } from '../../src/utils/analysisBuilder.js'
import { DEMO_TEMPLATES, TEMPLATES, practiceTable, templateSteps } from '../../src/utils/analysisExamples.js'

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

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..')
const CHARACTER_SYMBOL = /[\u{1F000}-\u{1FAFF}\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\u25A0-\u25FF\u21A6\u21AA\u21C5\u21E5\u21E9\uFF0B\uFF0D\uFE0F]/u
const filesIn = (dir, endings) => fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true }).flatMap(entry => {
  const relative = path.join(dir, entry.name)
  if (entry.isDirectory()) return filesIn(relative, endings)
  return endings.some(ending => entry.name.endsWith(ending)) ? [relative] : []
})

describe('own symbols instead of characters', () => {
  it('no page, text, task, tool window or guide uses a character symbol', () => {
    const files = [...filesIn('frontend/src', ['.vue', '.js', '.json', '.html', '.css']), ...filesIn('backend/eeg_api/resources', ['.html']),
      ...filesIn('tools', ['.html']).filter(file => !file.includes(`${path.sep}installer${path.sep}`)),
      ...['HANDBUCH.md', 'MANUAL.md', 'DEVELOPER.md', 'FEATURES.md', 'FUNKTIONEN.md', 'INSTALLATION.md', 'INSTALLATION.en.md', 'addons.md'].map(name => path.join('docs', name)),
      ...filesIn('docs/anleitungen', ['.md'])]
    const found = []
    for (const file of files) {
      fs.readFileSync(path.join(ROOT, file), 'utf-8').split('\n').forEach((line, index) => {
        const hit = line.match(CHARACTER_SYMBOL)
        if (hit) found.push(`${file}:${index + 1} ${hit[0]}`)
      })
    }
    expect(found).toEqual([])
  })

  it('the new symbols exist and colour only states', () => {
    for (const name of ['pause', 'circle', 'halfCircle', 'dot', 'star']) expect(ICONS[name]?.length > 0, name).toBe(true)
    for (const { name } of Object.values(PREFLIGHT_ICONS)) expect(ICONS[name]?.length > 0, name).toBe(true)
    expect(PREFLIGHT_ICONS.ok.tone).toBe('ok')
    expect(PREFLIGHT_ICONS.err.tone).toBe('error')
    const icon = fs.readFileSync(path.join(ROOT, 'frontend/src/components/ui/AppIcon.vue'), 'utf-8')
    for (const tone of ['ok', 'error', 'warn', 'muted', 'accent']) expect(icon.includes(`.tone-${tone}`), tone).toBe(true)
    expect(fs.readFileSync(path.join(ROOT, 'frontend/src/components/ui/BaseModal.vue'), 'utf-8')).toMatch(/<AppIcon name="x" :size="18" \/>/)
  })
})
