import { describe, expect, it } from 'vitest'
import { buildAiTemplate } from '@/addons/aiTemplate'
import { ADDON_TASKS } from '@/addons/tasks'
import { buildSrcdoc } from '@/utils/addons/addonFrame'
import { checkAddon } from '@/utils/addons/addons'
import { joinTables, PRACTICE_TABLES, runSteps, wideKey } from '@/utils/analysis'
import { practiceTable, TEMPLATES, templateSteps } from '@/utils/analysis/analysisExamples'
import { locale } from '../support.js'

const near = (value, wanted, digits = 6) => Math.abs(value - wanted) < 0.5 * 10 ** -digits
const keys = (table) => table.columns.map(column => column.key)
const text = (key, label = key) => ({ key, label, type: 'text' })
const number = (key, label = key) => ({ key, label, type: 'number' })

describe('ready tasks', () => {
  const taskCode = (key) => ADDON_TASKS.find(task => task.key === key).code

  it('every task passes the add-on check without a hint', () => {
    for (const { key, code } of ADDON_TASKS) {
      const result = checkAddon(code)
      expect([result.ok, result.notes], key).toEqual([true, []])
    }
  })

  it('every task speaks German and English, sends every marker it names and saves every result it names', () => {
    for (const { key: name, code } of ADDON_TASKS) {
      const { manifest } = checkAddon(code)
      expect(code, name).toContain("eeg.language === 'en'")
      expect(manifest.triggers.filter(trigger => !code.includes(`'${trigger.code}'`)).map(trigger => trigger.code), name).toEqual([])
      expect(manifest.outputs.filter(output => !code.includes(`${output.key}:`)).map(output => output.key), name).toEqual([])
      expect(manifest.outputs.some(output => output.type === 'json'), name).toBe(name !== 'breathing')
      expect(/Math\.random\(\)\s*-\s*0?\.5/.test(code), name).toBe(false)
    }
  })

  it('the marker codes of the tasks do not overlap - not with each other, not with the standard markers or the disturbances', () => {
    const seen = new Map()
    for (const { key: name, code } of ADDON_TASKS) {
      for (const trigger of checkAddon(code).manifest.triggers) {
        expect(seen.has(trigger.code), `${trigger.code} in ${name} and ${seen.get(trigger.code)}`).toBe(false)
        seen.set(trigger.code, name)
        const number = Number(trigger.code)
        expect(number >= 20 && number <= 89, `${name}: ${trigger.code}`).toBe(true)
      }
    }
    expect(seen.size).toBe(28)
  })

  it('an add-on knows the number of its session (for an order that takes turns); a test run counts as 0', () => {
    expect(buildSrcdoc('<html><head></head></html>', { session: 7 })).toContain('"session":7')
    expect(buildSrcdoc('<html><head></head></html>', {})).toContain('"session":0')
    expect(taskCode('stimulus_block')).toContain('eeg.session')
    for (const language of ['de', 'en']) expect(buildAiTemplate('', language), language).toContain('eeg.session')
  })
})

describe('two whole experiments', () => {
  const NAMES = { eyes: ['Augen auf', 'Augen zu'], eyesWord: 'Augen', rest: 'Ruhe', delta: 'Alpha minus Ruhe' }
  it('the practice tables: a resting measurement like the EEG source gives it, and stimuli with rating, rank and alpha', () => {
    expect(PRACTICE_TABLES.slice(0, 4)).toEqual(['answers', 'pulse', 'rest', 'stimuli'])
    const rest = practiceTable('rest', { eyes: ['Eyes open', 'Eyes closed'] })
    expect(keys(rest)).toEqual(['subject', 'label', 'segment', 'value'])
    expect(rest.rows.length).toBe(48)
    expect(rest.rows.slice(0, 4).map(row => [row.subject, row.label, row.segment])).toEqual([['P01', 'Eyes open', 1], ['P01', 'Eyes closed', 2],
      ['P01', 'Eyes open', 3], ['P01', 'Eyes closed', 4]])
    const stimuli = practiceTable('stimuli', NAMES)
    expect(keys(stimuli)).toEqual(['subject', 'stimulus', 'position', 'rating', 'rank', 'alpha'])
    expect(stimuli.rows.length).toBe(60)
    expect(stimuli.rows[0]).toEqual({ subject: 'P01', stimulus: 'Ruhe', position: 0, rating: null, rank: null, alpha: 0.31 })
    expect(stimuli.rows.slice(1, 6).map(row => row.position)).toEqual([1, 2, 3, 4, 5])
    for (const subject of ['P01', 'P10']) {
      expect(stimuli.rows.filter(row => row.subject === subject && row.rank !== null).map(row => row.rank).sort()).toEqual([1, 2, 3, 4, 5])
    }
    for (const column of [...rest.columns, ...stimuli.columns]) expect(Boolean(column.labelKey), column.key).toBe(true)
  })

  it('alpha with eyes closed: the blocks give the numbers a statistics program gives (SciPy: paired t = -5.5203, df = 11, p = 0.00018)', () => {
    const steps = templateSteps('practice_alpha', NAMES)
    expect(steps.map(step => step.type)).toEqual(['source', 'summarize', 'chart', 'reshape', 'test'])
    expect([steps[4].first, steps[4].second]).toEqual(['', ''])
    steps[4].first = wideKey('breit', 'Augen auf')
    steps[4].second = wideKey('breit', 'Augen zu')
    const results = runSteps(practiceTable('rest', NAMES), steps)
    expect(results[1].table.rows.length).toBe(24)
    expect(results[2].chart.boxes.map(box => [box.x, box.n, Math.round(box.mean * 100) / 100])).toEqual([['Augen auf', 12, 0.19], ['Augen zu', 12, 0.26]])
    expect(keys(results[3].table)).toEqual(['subject', 'w_breit_augen_auf', 'w_breit_augen_zu'])
    const test = results[4].test
    expect(near(test.t, -5.5202522) && test.df === 11 && near(test.p, 0.0001806, 7)).toBe(true)
    expect(near(test.d, -1.5935596)).toBe(true)
    expect(results[4].warnings).toEqual([])
  })

  it('comparing stimuli: all points look like a relationship, the honest test across the people leaves it open', () => {
    const steps = templateSteps('practice_stimuli', NAMES)
    expect(steps.map(step => step.type)).toEqual(['source', 'compute', 'filter', 'chart', 'summarize', 'test'])
    expect(steps[5].value).toBe('')
    steps[5].value = 'rho'
    const results = runSteps(practiceTable('stimuli', NAMES), steps)
    expect(results[1].warnings).toBe(undefined)
    expect(results[1].table.columns.at(-1).label).toBe('Alpha minus Ruhe')
    expect(results[2].table.rows.length).toBe(50)
    const all = results[3].chart.fits[0]
    expect(all.n === 50 && near(all.r, 0.3131688) && near(all.p, 0.0267971, 7)).toBe(true)
    expect(results[4].table.rows.map(row => Math.round(row.rho * 100) / 100)).toEqual([0.82, 0.82, 0.87, 0.67, 1, 0.55, 0.16, 0.39, -0.7, -0.8])
    const test = results[5].test
    expect(near(test.mean1, 0.3785796) && near(test.t, 1.8582359) && near(test.p, 0.096083, 6)).toBe(true)
  })

  it('the templates for a real measurement: the same blocks on the EEG of a study', () => {
    const alpha = templateSteps('alpha_eyes', { ...NAMES, eyes: ['Eyes open', 'Eyes closed'], eyesWord: 'Eyes' })
    expect(alpha.map(step => step.type)).toEqual(['source', 'filter', 'summarize', 'chart', 'reshape', 'test'])
    expect([alpha[0].kind, alpha[0].band, alpha[1].value]).toEqual(['eeg', 'alpha', 'Eyes'])
    expect([alpha[5].first, alpha[5].second]).toEqual(['w_breit_eyes_open', 'w_breit_eyes_closed'])
    const rows = practiceTable('rest', { eyes: ['Eyes open', 'Eyes closed'] }).rows
    const measured = { columns: practiceTable('rest').columns, rows: [...rows, { subject: 'P01', label: 'End of the resting measurement', segment: 5, value: 0.2 },
      { subject: 'P01', label: '', segment: 0, value: 0.2 }] }
    const results = runSteps(measured, alpha)
    expect(near(results[5].test.t, -5.5202522)).toBe(true)

    const compare = templateSteps('stimuli_compare', NAMES)
    expect(compare.map(step => step.type)).toEqual(['source', 'reshape', 'join', 'compute', 'filter', 'summarize', 'test'])
    expect([compare[1].kind, compare[1].value]).toEqual(['unpack', ''])
    expect(compare[2].on).toEqual([{ left: 'session_id', right: 'session_id' }, { left: 'u_werte_stimulus', right: 'label' }])
    const entries = (alphas) => JSON.stringify([{ stimulus: 'Ruhe', kind: 'rest', position: 0, rating: null, rank: null },
      ...alphas.map((unused, i) => ({ stimulus: `Lied ${i}`, kind: 'audio', position: i + 1, rating: [2, 5, 6, 9][i], rank: 4 - i }))])
    const answers = { columns: [text('subject'), number('session_id'), text('a7', 'Reize: Einzelwerte')],
      rows: [{ subject: 'P1', session_id: 1, a7: entries([1, 2, 3, 4]) }, { subject: 'P2', session_id: 2, a7: entries([1, 2, 3, 4]) }] }
    const eeg = { columns: [number('session_id'), text('label'), number('value')], rows: [1, 2].flatMap(session => [
      { session_id: session, label: 'Ruhe', value: 0.2 }, { session_id: session, label: 'Pause', value: 0.3 }, { session_id: session, label: 'Pause', value: 0.3 },
      ...[0, 1, 2, 3].map(i => ({ session_id: session, label: `Lied ${i}`, value: 0.2 + (session === 1 ? i : -i) * 0.01 }))]) }
    compare[1].value = 'a7'
    const joined = runSteps(answers, compare, { join: (join, table) => joinTables(table, eeg, join) })
    expect(joined[2].warnings).toEqual([{ code: 'join_matched', params: { matched: 10, total: 10 } }])
    expect(joined[5].table.rows.map(row => [row.subject, row.n, row.rho])).toEqual([['P1', 4, 1], ['P2', 4, -1]])
    expect(joined[6].test.mean1).toBe(0)
  })

  it('the examples and the templates for a real measurement stand at the end of the list', () => {
    expect(TEMPLATES.filter(template => template.group !== 'demo').map(template => template.id).slice(-4))
      .toEqual(['practice_alpha', 'alpha_eyes', 'practice_stimuli', 'stimuli_compare'])
  })

  it('the words of the practice data are the words the tasks write into their markers', () => {
    const task = (key) => ADDON_TASKS.find(entry => entry.key === key).code
    for (const language of ['de', 'en']) {
      const { eyes, rest } = locale(language).builder.practice
      for (const word of [eyes.open, eyes.closed]) expect(task('rest_eeg'), word).toContain(`'${word}'`)
      expect(task('stimulus_block'), language).toContain(`rest: '${rest}'`)
      expect(eyes.open.toLowerCase()).toContain(eyes.word.toLowerCase())
    }
  })
})
