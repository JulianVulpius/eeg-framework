import { GROUP_TESTS, TEST_KINDS } from './blocks'
import { isEmpty, sumOf, toNumber } from './numbers'
import { anovaTest, chiSquare, cronbach, mannWhitney, oneSampleTest, pairedTest, welchTest, wilcoxonTest } from './significance'
import { chosenKeys, columnOf, fail, needColumn, needColumns, statColumn } from './table'

export const SMALL_SAMPLE = 10
const MIN_EXPECTED = 5
const SIGNIFICANT = 0.05
const RANK_TESTS = ['mannwhitney', 'wilcoxon']

export function runTest (table, step) {
  if (!TEST_KINDS.includes(step.kind)) return fail('choose_option')
  const task = GROUP_TESTS.includes(step.kind) ? groupTask(table, step) : columnTask(table, step)
  if (task.error) return task
  const result = task.run()
  if (result.error) return result
  const test = { ...result.test, names: task.names, keys: task.keys, repeated: task.sides.some(rows => hasRepeatedPerson(table, rows)) }
  return { table, test, warnings: warningsOf(step.kind, test) }
}

function columnTask (table, step) {
  const number = { number: step.kind !== 'chi2' }
  const keys = keysOf(step)
  if (step.kind === 'cronbach' && keys.length < 2) return fail('choose_two_columns')
  const problem = needColumns(table, keys, number)
  if (problem) return problem
  if (keys.length > 1 && keys[0] === keys[1]) return fail('choose_two_columns')
  const mu = isEmpty(step.mu) ? 0 : toNumber(step.mu)
  if (step.kind === 'onesample' && mu === null) return fail('enter_value')

  const isFilled = (cell) => (step.kind === 'chi2' ? !isEmpty(cell) : toNumber(cell) !== null)
  const rows = table.rows.filter(row => keys.every(key => isFilled(row[key])))
  const values = keys.map(key => rows.map(row => row[key]))
  const names = keys.map(key => columnOf(table, key).label)
  const run = {
    paired: () => pairedTest(...values),
    wilcoxon: () => wilcoxonTest(...values),
    chi2: () => chiSquare(...values),
    onesample: () => oneSampleTest(values[0], mu),
    cronbach: () => cronbach(names.map((name, index) => ({ name, values: values[index] })))
  }[step.kind]
  return { run, names, keys, sides: [rows] }
}

function keysOf (step) {
  if (step.kind === 'cronbach') return [...new Set(chosenKeys(step.columns))]
  return step.kind === 'onesample' ? [step.value] : [step.first, step.second]
}

function groupTask (table, step) {
  const problem = needColumn(table, step.value, { number: true }) || needColumn(table, step.group)
  if (problem) return problem
  if (step.group === step.value) return fail('choose_two_columns')
  const names = step.kind === 'anova' ? allGroups(table, step) : twoGroups(table, step)
  if (names.error) return names
  const sides = names.map(name => table.rows.filter(row => groupOf(row, step) === name))
  const values = sides.map(rows => rows.map(row => row[step.value]))
  const run = {
    welch: () => welchTest(...values),
    mannwhitney: () => mannWhitney(...values),
    anova: () => anovaTest(names.map((name, index) => ({ name, values: values[index] })))
  }[step.kind]
  return { run, names, keys: [], sides }
}

const groupOf = (row, step) => (isEmpty(row[step.group]) || toNumber(row[step.value]) === null ? null : String(row[step.group]))

export function testGroups (table, step) {
  return [...new Set(table.rows.map(row => groupOf(row, step)).filter(name => name !== null))]
}

function allGroups (table, step) {
  const groups = testGroups(table, step)
  return groups.length < 2 ? fail('test_one_group', { n: groups.length }) : groups
}

function twoGroups (table, step) {
  const groups = testGroups(table, step)
  const chosen = [step.a, step.b].filter(name => !isEmpty(name)).map(String)
  const pair = chosen.length ? chosen : groups
  if (pair.length !== 2 || pair[0] === pair[1]) return fail('test_choose_groups', { n: groups.length })
  const gone = pair.find(name => !groups.includes(name))
  return gone === undefined ? pair : fail('test_group_gone', { value: gone })
}

function hasRepeatedPerson (table, rows) {
  if (!columnOf(table, 'subject')) return false
  const people = rows.map(row => row.subject).filter(subject => !isEmpty(subject)).map(String)
  return new Set(people).size < people.length
}

function warningsOf (kind, test) {
  const smallest = Math.min(test.n1, test.n2 ?? test.n1)
  const found = [
    [test.repeated, 'test_repeated', {}],
    [smallest < SMALL_SAMPLE, 'test_small', { n: smallest }],
    [RANK_TESTS.includes(kind) && !test.exact, 'test_ties', {}],
    [kind === 'wilcoxon' && test.used < test.n1, 'test_zero_differences', { n: test.n1 - test.used }],
    [kind === 'chi2' && test.min_expected < MIN_EXPECTED, 'chi2_expected', { value: Math.round(test.min_expected * 10) / 10 }],
    [kind === 'anova' && test.sides.length > 2 && test.p < SIGNIFICANT, 'anova_which', {}]
  ]
  return found.filter(([applies]) => applies).map(([, code, params]) => ({ code, params }))
}

const RESULT_STATS = {
  welch: ['difference', 'ci_low', 'ci_high', 't', 'df', 'p', 'd'],
  paired: ['difference', 'ci_low', 'ci_high', 't', 'df', 'p', 'dz'],
  onesample: ['mu', 'difference', 'ci_low', 'ci_high', 't', 'df', 'p', 'd'],
  mannwhitney: ['u', 'p', 'rb'],
  wilcoxon: ['w', 'n_used', 'p', 'rb'],
  anova: ['f', 'df1', 'df2', 'p', 'eta2'],
  chi2: ['chi2', 'df', 'p', 'v', 'n'],
  cronbach: ['alpha', 'items', 'n']
}

export function testTables (test, names = {}) {
  const values = { ...test, ci_low: test.low, ci_high: test.high, dz: test.d, n_used: test.used }
  const stats = RESULT_STATS[test.kind]
  return {
    sides: sidesTable(test, { key: 'name', label: names.side || 'group', type: 'text' }),
    result: { columns: stats.map(statColumn), rows: [Object.fromEntries(stats.map(name => [name, values[name]]))] }
  }
}

function sidesTable (test, side) {
  if (test.kind === 'chi2') return countsTable(test, side)
  const nameOf = (index, fallback) => test.names?.[index] ?? fallback
  if (test.sides) {
    const stats = test.kind === 'cronbach' ? ['r_it', 'alpha_without'] : ['n', 'mean', 'sd']
    return { columns: [side, ...stats.map(statColumn)], rows: test.sides.map((row, index) => ({ ...row, name: nameOf(index, row.name) })) }
  }
  const stats = RANK_TESTS.includes(test.kind) ? ['n', 'median', 'mean', 'sd'] : ['n', 'mean', 'sd']
  const rows = (test.kind === 'onesample' ? [1] : [1, 2]).map(number => ({
    name: nameOf(number - 1, ''), ...Object.fromEntries(stats.map(stat => [stat, test[`${stat}${number}`]]))
  }))
  return { columns: [side, ...stats.map(statColumn)], rows }
}

function countsTable (test, side) {
  const columns = [side, ...test.columns.map((name, index) => ({ key: `c${index}`, label: name, type: 'number' })), statColumn('total')]
  const rows = test.rows.map((name, index) => ({
    name, ...Object.fromEntries(test.counts[index].map((count, column) => [`c${column}`, count])), total: sumOf(test.counts[index])
  }))
  return { columns, rows }
}
