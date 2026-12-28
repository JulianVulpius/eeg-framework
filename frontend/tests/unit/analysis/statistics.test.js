import { describe, expect, it } from 'vitest'
import {
  alphaWord, anovaTest, applyStep, chi2Upper, chiSquare, COLUMN_TESTS, cronbach, effectSize, effectWord, fUpper,
  GROUP_TESTS, kendall, mannWhitney, newStep, normalTwoSided, oneSampleTest, PAIR_STATS, pairedTest, pearson, runSteps,
  scatterData, scatterTable, SMALL_SAMPLE, spearman, tCritical, TEST_KINDS, testGroups, testTables, tTwoSided, welchTest,
  wilcoxonTest, WRONG_P
} from '@/utils/analysis'

const near = (value, wanted, digits = 6) => Math.abs(value - wanted) < 0.5 * 10 ** -digits
const SLEEP_1 = [0.7, -1.6, -0.2, -1.2, -0.1, 3.4, 3.7, 0.8, 0.0, 2.0]
const SLEEP_2 = [1.9, 0.8, 1.1, 0.1, -0.1, 4.4, 5.5, 1.6, 4.6, 3.4]
const sleepTable = (firstOfB = 11) => ({
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' }, { key: 'medicine', label: 'Mittel', type: 'text' },
    { key: 'extra', label: 'Mehr Schlaf (h)', type: 'number' }],
  rows: [...SLEEP_1.map((extra, i) => ({ subject: `P${i + 1}`, medicine: 'A', extra })), ...SLEEP_2.map((extra, i) => ({ subject: `P${i + firstOfB}`, medicine: 'B', extra }))]
})
const wideTable = () => ({
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' }, { key: 'before', label: 'vorher', type: 'number' },
    { key: 'after', label: 'nachher', type: 'number' }],
  rows: SLEEP_1.map((before, i) => ({ subject: `P${i + 1}`, before, after: SLEEP_2[i] }))
})

describe('the t distribution', () => {
  it('two-sided p values (R: 2 * pt(-abs(t), df); SciPy: 2 * t.sf)', () => {
    expect(near(tTwoSided(2.228, 10), 0.0500118, 6)).toBe(true)
    expect(near(tTwoSided(-1.8608, 17.776), 0.0793966, 6)).toBe(true)
    expect(near(tTwoSided(-4.0621, 9), 0.0028330, 6)).toBe(true)
    expect(tTwoSided(0, 5)).toBe(1)
    expect(tTwoSided(1, 0)).toBe(null)
    expect(tTwoSided(NaN, 5)).toBe(null)
  })

  it('critical values (R: qt(0.975, df); SciPy: t.ppf)', () => {
    expect(near(tCritical(9), 2.262157, 5)).toBe(true)
    expect(near(tCritical(17.776), 2.102821, 5)).toBe(true)
    expect(near(tCritical(1), 12.7062, 3)).toBe(true)
    expect(near(tCritical(1000), 1.962339, 5)).toBe(true)
    expect(tCritical(0)).toBe(null)
  })
})

describe('t tests - the numbers a statistics program gives', () => {
  it('Welch - R: t.test(extra ~ group, data = sleep)', () => {
    const { test } = welchTest(SLEEP_1, SLEEP_2)
    expect(near(test.t, -1.8608135)).toBe(true)
    expect(near(test.df, 17.776474, 5)).toBe(true)
    expect(near(test.p, 0.0793941)).toBe(true)
    expect(near(test.low, -3.3654832)).toBe(true)
    expect(near(test.high, 0.2054832)).toBe(true)
    expect(near(test.mean1, 0.75)).toBe(true)
    expect(near(test.mean2, 2.33)).toBe(true)
    expect(near(test.difference, -1.58)).toBe(true)
    expect(near(test.d, -0.8321811)).toBe(true)
    expect([test.n1, test.n2]).toEqual([10, 10])
  })

  it('paired - R: t.test(extra ~ group, data = sleep, paired = TRUE)', () => {
    const { test } = pairedTest(SLEEP_1, SLEEP_2)
    expect(near(test.t, -4.0621277)).toBe(true)
    expect(test.df).toBe(9)
    expect(near(test.p, 0.0028329)).toBe(true)
    expect(near(test.difference, -1.58)).toBe(true)
    expect(near(test.low, -2.4598858)).toBe(true)
    expect(near(test.high, -0.7001142)).toBe(true)
    expect(near(test.d, -1.2845576)).toBe(true)
  })

  it('groups of different size: 1..6 against 4, 6, 8, 10', () => {
    const { test } = welchTest([1, 2, 3, 4, 5, 6], [4, 6, 8, 10])
    expect(near(test.t, -2.3333333)).toBe(true)
    expect(near(test.df, 5.0931532)).toBe(true)
    expect(near(test.p, 0.0659876)).toBe(true)
    expect(near(test.low, -7.3347571)).toBe(true)
    expect(near(test.high, 0.3347571)).toBe(true)
    expect(near(test.d, -1.6165808)).toBe(true)
  })

  it('too few values or no spread: an error in words, no number', () => {
    expect(welchTest([1], [1, 2, 3]).error.code).toBe('test_too_few')
    expect(welchTest([2, 2, 2], [2, 2, 2]).error.code).toBe('test_no_spread')
    expect(pairedTest([1, 2], [1, '']).error.code).toBe('test_too_few')
    expect(pairedTest([1, 2, 3], [2, 3, 4]).error.code).toBe('test_no_spread')
  })

  it('the block: two groups by themselves, the table goes on unchanged, few values are named', () => {
    const table = sleepTable()
    const step = { ...newStep('test'), value: 'extra', group: 'medicine' }
    expect(TEST_KINDS.slice(0, 2)).toEqual(['welch', 'paired'])
    expect(step.kind).toBe('welch')
    const result = applyStep(table, step)
    expect(result.table).toBe(table)
    expect(result.test.names).toEqual(['A', 'B'])
    expect(near(result.test.t, -1.8608135)).toBe(true)
    expect(result.warnings).toEqual([])
    expect(SMALL_SAMPLE).toBe(10)
    expect(testGroups(table, step)).toEqual(['A', 'B'])
    expect(near(applyStep(table, { ...step, a: 'B', b: 'A' }).test.t, 1.8608135)).toBe(true)

    const few = { ...table, rows: table.rows.filter((row, i) => i % 2 === 0) }
    expect(applyStep(few, step).warnings).toEqual([{ code: 'test_small', params: { n: 5 } }])
  })

  it('the block: three groups ask which two; a group that is gone is named', () => {
    const table = sleepTable()
    table.rows.push({ subject: 'P21', medicine: 'C', extra: 1 }, { subject: 'P22', medicine: 'C', extra: 2 })
    const step = { ...newStep('test'), value: 'extra', group: 'medicine' }
    expect(applyStep(table, step).error).toEqual({ code: 'test_choose_groups', params: { n: 3 } })
    expect(applyStep(table, { ...step, a: 'A', b: 'A' }).error.code).toBe('test_choose_groups')
    expect(applyStep(table, { ...step, a: 'A', b: '' }).error.code).toBe('test_choose_groups')
    expect(applyStep(table, { ...step, a: 'A', b: 'Z' }).error).toEqual({ code: 'test_group_gone', params: { value: 'Z' } })
    expect(near(applyStep(table, { ...step, a: 'A', b: 'B' }).test.t, -1.8608135)).toBe(true)
    expect(applyStep(table, { ...step, value: 'medicine' }).error.code).toBe('not_a_number')
    expect(applyStep(table, { ...step, group: '' }).error.code).toBe('choose_column')
  })

  it('the block: the same person several times in a group is named (one row per person)', () => {
    const table = sleepTable()
    table.rows.push({ subject: 'P1', medicine: 'A', extra: 0.5 })
    const result = applyStep(table, { ...newStep('test'), value: 'extra', group: 'medicine' })
    expect(result.warnings.map(warning => warning.code)).toEqual(['test_repeated'])
    expect(WRONG_P).toContain('test_repeated')
  })

  it('the block: the same people in several groups are named, also after averaging per person and group', () => {
    const table = sleepTable(1)
    const step = { ...newStep('test'), value: 'extra', group: 'medicine' }
    const sameIn = (rows, more) => applyStep(rows, { ...step, ...more }).warnings.filter(({ code }) => code.startsWith('test_same_people'))
    for (const kind of GROUP_TESTS) expect(sameIn(table, { kind }), kind).toEqual([{ code: 'test_same_people', params: { n: 10 } }])
    const averaged = applyStep(table, { ...newStep('summarize'), by: ['subject', 'medicine'], value: 'extra' }).table
    expect(sameIn(averaged, { value: 'mean' })).toEqual([{ code: 'test_same_people', params: { n: 10 } }])

    table.rows.push(...['P1', 'P2', '', ''].map((subject, i) => ({ subject, medicine: 'C', extra: i })))
    expect(sameIn(table, { kind: 'anova' })).toEqual([{ code: 'test_same_people_anova', params: { n: 10 } }])
    expect(sameIn(table, { a: 'A', b: 'C' })).toEqual([{ code: 'test_same_people', params: { n: 2 } }])
    const wrongIn = (step) => applyStep(table, { ...newStep('test'), ...step }).warnings.map(({ code }) => code).filter(code => WRONG_P.includes(code))
    expect(wrongIn({ kind: 'chi2', first: 'medicine', second: 'extra' })).toEqual(['chi2_repeated'])
    expect(wrongIn({ ...step, kind: 'anova' })).toEqual(['test_same_people_anova'])
    expect(wrongIn({ ...step, a: 'A', b: 'B' })).toEqual(['test_same_people'])
  })

  it('the block: before and after - two columns of the same people', () => {
    const table = wideTable()
    const step = { ...newStep('test'), kind: 'paired', first: 'before', second: 'after' }
    const result = applyStep(table, step)
    expect(near(result.test.t, -4.0621277)).toBe(true)
    expect(result.test.names).toEqual(['vorher', 'nachher'])
    expect(applyStep(table, { ...step, second: 'before' }).error.code).toBe('choose_two_columns')
    expect(applyStep(table, { ...step, second: '' }).error.code).toBe('choose_column')
    const numbers = testTables(result.test, { side: 'Spalte' })
    expect(numbers.sides.rows.map(row => row.name)).toEqual(['vorher', 'nachher'])
    expect(numbers.result.columns.map(column => column.key)).toEqual(['difference', 'ci_low', 'ci_high', 't', 'df', 'p', 'dz'])
    expect(testTables(applyStep(sleepTable(), { ...newStep('test'), value: 'extra', group: 'medicine' }).test).result.columns.map(c => c.key))
      .toEqual(['difference', 'ci_low', 'ci_high', 't', 'df', 'p', 'd'])
  })

  it('several tests in one analysis are named at every test, the relationships of a scatter plot count', () => {
    const one = { ...newStep('test'), value: 'extra', group: 'medicine' }
    const results = runSteps(sleepTable(), [newStep('source'), one, { ...one, id: 'second' }])
    expect(results[1].warnings).toEqual([{ code: 'test_many', params: { n: 2 } }])
    expect(results[2].warnings).toEqual([{ code: 'test_many', params: { n: 2 } }])
    expect(runSteps(sleepTable(), [newStep('source'), one])[1].warnings).toEqual([])
    const table = { ...LONG, rows: LONG.rows.map((row, i) => ({ ...row, subject: `P${i}` })) }
    const cloud = { ...newStep('chart'), kind: 'scatter', x: 'place', y: 'value' }
    const counted = (chart) => runSteps(table, [newStep('source'), chart])[1].warnings
    expect(counted(cloud)).toBeUndefined()
    table.rows.forEach((row, i) => { row.half = i % 2 ? 'a' : 'b' })
    table.columns = [...table.columns, text('half')]
    expect(counted({ ...cloud, series: 'half' })).toEqual([{ code: 'test_many', params: { n: 3 } }])
  })

  it('effect sizes in words follow Cohen', () => {
    expect([0.1, -0.3, 0.6, -1.2].map(effectSize)).toEqual(['tiny', 'small', 'medium', 'large'])
    expect(effectSize(NaN)).toBe(null)
  })
})

const keys = (table) => table.columns.map(column => column.key)
const text = (key, label = key) => ({ key, label, type: 'text' })
const number = (key, label = key) => ({ key, label, type: 'number' })
const LONG = {
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' }, text('label', 'Stimulus'), number('value', 'Alpha'), number('place', 'Platz')],
  rows: [
    ...[['Ruhe', 0.40, null], ['Lied A', 0.31, 1], ['Lied B', 0.35, 2], ['Lied C', 0.30, 3], ['Lied D', 0.42, 4], ['Lied E', 0.48, 5], ['Lied F', 0.45, 6]]
      .map(([label, value, place]) => ({ subject: 'P01', label, value, place })),
    ...[['Ruhe', 0.20, null], ['Lied A', 0.26, 2], ['Lied B', 0.22, 1], ['Lied C', 0.25, 3]].map(([label, value, place]) => ({ subject: 'P02', label, value, place }))
  ]
}
const CTRL = [4.17, 5.58, 5.18, 6.11, 4.50, 4.61, 5.17, 4.53, 5.33, 5.14]
const TRT1 = [4.81, 4.17, 4.41, 3.59, 5.87, 3.83, 6.03, 4.89, 4.32, 4.69]
const TRT2 = [6.31, 5.12, 5.54, 5.50, 5.37, 5.29, 4.92, 6.15, 5.80, 5.26]
const DEPRESSION_1 = [1.83, 0.50, 1.62, 2.48, 1.68, 1.88, 1.55, 3.06, 1.30]
const DEPRESSION_2 = [0.878, 0.647, 0.598, 2.05, 1.06, 1.29, 1.06, 3.14, 1.29]
const plants = () => ({
  columns: [text('subject'), text('group', 'Gruppe'), number('weight', 'Gewicht')],
  rows: [...CTRL.map((weight, i) => ({ subject: `c${i}`, group: 'ctrl', weight })), ...TRT1.map((weight, i) => ({ subject: `a${i}`, group: 'trt1', weight })),
    ...TRT2.map((weight, i) => ({ subject: `b${i}`, group: 'trt2', weight }))]
})
const cases = (counts, rowNames, columnNames) => counts.flatMap((row, r) => row.flatMap((n, c) => Array.from({ length: n }, () => ({ a: rowNames[r], b: columnNames[c] }))))

describe('statistics - the numbers a statistics program gives', () => {
  it('the distributions behind the tests (SciPy: chi2.sf, 2 * norm.sf, f.sf)', () => {
    expect(near(chi2Upper(3.84, 1), 0.0500435, 7)).toBe(true)
    expect(near(chi2Upper(12.3, 4), 0.0152544, 7)).toBe(true)
    expect(near(chi2Upper(2, 7), 0.9598404, 7)).toBe(true)
    expect(Math.abs(chi2Upper(40, 10) / 1.694474393e-05 - 1) < 1e-8).toBe(true)
    expect(near(normalTwoSided(1.96), 0.0499958, 7)).toBe(true)
    expect(near(normalTwoSided(-1), 0.3173105, 7)).toBe(true)
    expect(Math.abs(normalTwoSided(6) / 1.973175290e-09 - 1) < 1e-8).toBe(true)
    expect(normalTwoSided(0)).toBe(1)
    expect(near(fUpper(4.846, 2, 27), 0.0159110, 7)).toBe(true)
    expect(near(fUpper(0.4, 3, 12), 0.7555447, 7)).toBe(true)
    expect(near(fUpper(1.7, 5, 100), 0.1415233, 7)).toBe(true)
  })

  it('Spearman and Kendall: exact p without ties, the approximation with ties (SciPy: spearmanr, kendalltau)', () => {
    const x = [1.2, 2.4, 3.1, 4.8, 5.0, 6.7, 7.1, 8.9]
    const y = [2.1, 1.9, 3.8, 4.1, 6.0, 5.5, 8.2, 7.9]
    const tx = [1, 2, 2, 3, 4, 4, 5, 6, 7, 7]
    const ty = [2, 1, 3, 3, 5, 4, 6, 6, 8, 9]
    expect(near(spearman(x, y).rho, 0.9285714) && near(spearman(x, y).p, 0.0008630, 7)).toBe(true)
    expect(near(spearman(tx, ty).rho, 0.9630815) && Math.abs(spearman(tx, ty).p / 7.772909505e-06 - 1) < 1e-8).toBe(true)
    const exact = kendall(x, y)
    expect(near(exact.tau, 0.7857143) && near(exact.p, 0.0055060, 7) && exact.exact).toBe(true)
    const tied = kendall(tx, ty)
    expect(near(tied.tau, 0.8941795) && near(tied.p, 0.0005263, 7) && !tied.exact).toBe(true)
    expect(spearman([1, 2], [2, 1])).toEqual({ n: 2, rho: null, p: null })
    expect(kendall([1, 2, 3], [5, 5, 5]).tau).toBe(null)
    expect(spearman([1, 'x', 3, 4, ''], [2, 9, 1, 5, 7]).n).toBe(3)
  })

  it('the scatter plot names the rank correlations beside r', () => {
    const table = { columns: [number('x'), number('y')], rows: [1.2, 2.4, 3.1, 4.8, 5.0, 6.7, 7.1, 8.9].map((x, i) => ({ x, y: [2.1, 1.9, 3.8, 4.1, 6.0, 5.5, 8.2, 7.9][i] })) }
    const numbers = scatterTable(scatterData(table, { x: 'x', y: 'y' }))
    expect(keys(numbers)).toEqual(['n', 'r', 'r2', 'p', 'slope', 'intercept', 'rho', 'p_rho', 'tau', 'p_tau'])
    expect(near(numbers.rows[0].rho, 0.9285714) && near(numbers.rows[0].tau, 0.7857143)).toBe(true)
    expect(numbers.columns.find(column => column.key === 'p_tau').format).toBe('p')
  })

  it('"Zusammenfassen" with a second column: the relationship per person (SciPy: pearsonr, spearmanr, kendalltau)', () => {
    const result = applyStep(LONG, { ...newStep('summarize'), by: ['subject'], value: 'place', with: 'value' })
    expect(keys(result.table)).toEqual(['subject', ...PAIR_STATS])
    const [one, two] = result.table.rows
    expect(one.n).toBe(6)
    expect(near(one.r, 0.8559202) && near(one.rho, 0.7714286) && near(one.tau, 0.6)).toBe(true)
    expect(two.n).toBe(3)
    expect(applyStep(LONG, { ...newStep('summarize'), value: 'place', with: 'place' }).error.code).toBe('choose_two_columns')
    expect(applyStep(LONG, { ...newStep('summarize'), value: 'place', with: 'label' }).error.code).toBe('not_a_number')
    expect(keys(applyStep(LONG, { ...newStep('summarize'), by: ['subject'], value: 'value' }).table)).toEqual(['subject', 'n', 'mean', 'sd', 'se', 'median', 'min', 'max'])
  })

  it('one group against a value (SciPy: ttest_1samp)', () => {
    const { test } = oneSampleTest([0.31, -0.12, 0.45, 0.6, 0.22, -0.05, 0.38, 0.51, 0.09, 0.27], 0.1)
    expect(near(test.t, 2.2230371) && near(test.p, 0.0532992, 7) && test.df === 9).toBe(true)
    expect(near(test.low, -0.0029212) && near(test.high, 0.3349212)).toBe(true)
    expect(near(test.difference, 0.166)).toBe(true)
    expect(oneSampleTest([1], 0).error.code).toBe('test_too_few')
    expect(oneSampleTest([2, 2, 2], 0).error.code).toBe('test_no_spread')
  })

  it('Mann-Whitney U (SciPy: mannwhitneyu, exact and with ties)', () => {
    const exact = mannWhitney([1.1, 2.5, 3.3, 4.7, 5.2], [3.9, 6.1, 7.4, 8.8, 9.0, 10.3]).test
    expect(exact.u).toBe(2)
    expect(near(exact.p, 0.0173160, 7) && exact.exact).toBe(true)
    expect(near(exact.rb, 2 * 2 / 30 - 1)).toBe(true)
    const tied = mannWhitney([1, 2, 2, 3, 4], [2, 3, 4, 4, 5, 6]).test
    expect(tied.u).toBe(5.5)
    expect(near(tied.p, 0.0933772, 7) && !tied.exact).toBe(true)
    expect(mannWhitney([1], [2, 3]).error.code).toBe('test_too_few')
    expect(mannWhitney([2, 2], [2, 2]).error.code).toBe('test_no_spread')
  })

  it('Wilcoxon signed rank (SciPy: wilcoxon; R: V and the p of its help page)', () => {
    const exact = wilcoxonTest(DEPRESSION_1, DEPRESSION_2).test
    expect(exact.w).toBe(40)
    expect(exact.p).toBe(0.0390625)
    expect(exact.exact).toBe(true)
    const sleep = wilcoxonTest(SLEEP_1, SLEEP_2).test
    expect(sleep.w).toBe(0)
    expect(sleep.used).toBe(9)
    expect(near(sleep.p, 0.0090907, 7) && !sleep.exact).toBe(true)
    expect(sleep.rb).toBe(-1)
    const zeros = wilcoxonTest([5, 7, 3, 9, 6, 6, 8, 4, 7, 10, 2, 5], [4, 7, 5, 6, 6, 3, 9, 1, 4, 8, 2, 3]).test
    expect(zeros.used).toBe(9)
    expect(Math.min(zeros.w, 45 - zeros.w)).toBe(5.5)
    expect(near(zeros.p, 0.0475923, 7)).toBe(true)
    expect(wilcoxonTest([1, 2, 3], [1, 2, 3]).error.code).toBe('test_no_spread')
  })

  it('equal decimal numbers have no spread, even when their sum is rounded', () => {
    const same = (value, count) => Array(count).fill(value)
    expect(welchTest(same(3.7, 49), same(3.7, 30)).error.code).toBe('test_no_spread')
    expect(pairedTest([3.4, 2.8, 4.1, 3.9, 2.2], [3.3, 2.7, 4.0, 3.8, 2.1]).error.code).toBe('test_no_spread')
    expect(oneSampleTest(same(0.1, 10), 0).error.code).toBe('test_no_spread')
    const groups = [['a', 10], ['b', 12], ['c', 7]].map(([name, count]) => ({ name, values: same(3.7, count) }))
    expect(anovaTest(groups).error.code).toBe('test_no_spread')
    expect(cronbach([{ name: 'a', values: same(3.7, 6) }, { name: 'b', values: same(0.1, 6) }]).error.code).toBe('test_no_spread')
    expect(pearson(same(0.1, 20), same(1.2, 20))).toMatchObject({ n: 20, r: null, p: null })
    const table = { columns: [{ key: 'v', label: 'v', type: 'number' }], rows: same(0.1, 10).map(v => ({ v })) }
    expect(applyStep(table, { ...newStep('compute'), kind: 'zscore', columns: ['v'] }).error.code).toBe('no_spread')
    expect(near(welchTest([1e9, 1e9 + 1, 1e9 + 2], [1e9 + 3, 1e9 + 4, 1e9 + 5]).test.t, -3.6742346)).toBe(true)
  })

  it('one-way ANOVA (SciPy: f_oneway; R: summary(aov(weight ~ group, PlantGrowth)))', () => {
    const { test } = anovaTest([{ name: 'ctrl', values: CTRL }, { name: 'trt1', values: TRT1 }, { name: 'trt2', values: TRT2 }])
    expect(near(test.f, 4.8460879) && near(test.p, 0.0159100, 7)).toBe(true)
    expect([test.df1, test.df2]).toEqual([2, 27])
    expect(near(test.eta2, 0.2641483)).toBe(true)
    expect(test.sides.map(side => side.n)).toEqual([10, 10, 10])
    expect(anovaTest([{ name: 'a', values: [1, 2] }]).error.code).toBe('test_choose_groups')
    expect(anovaTest([{ name: 'a', values: [1, 1] }, { name: 'b', values: [2, 2] }]).error.code).toBe('test_no_spread')
  })

  it('chi squared: Yates for 2 x 2, Cramér\'s V from the uncorrected value (SciPy: chi2_contingency, association)', () => {
    const small = cases([[12, 5], [6, 14]], ['A', 'B'], ['ja', 'nein'])
    const two = chiSquare(small.map(row => row.a), small.map(row => row.b)).test
    expect(near(two.chi2, 4.5439392) && near(two.p, 0.0330355, 7) && two.df === 1 && two.yates).toBe(true)
    expect(near(two.v, 0.4046938) && near(two.min_expected, 8.2702703)).toBe(true)
    expect(two.counts).toEqual([[12, 5], [6, 14]])
    const wide = cases([[10, 20, 30], [25, 15, 10]], ['A', 'B'], ['x', 'y', 'z'])
    const three = chiSquare(wide.map(row => row.a), wide.map(row => row.b)).test
    expect(near(three.chi2, 16.3690476) && near(three.p, 0.0002789, 7) && three.df === 2 && !three.yates).toBe(true)
    expect(near(three.v, 0.3857584)).toBe(true)
    expect(chiSquare(['a', 'a'], ['x', 'y']).error.code).toBe('test_one_category')
  })

  it('Cronbach\'s alpha with the item statistics (numpy, from the formula)', () => {
    const items = [[4, 5, 3, 4, 2, 5, 3, 4, 1, 2], [3, 5, 3, 5, 2, 4, 2, 4, 2, 2], [4, 4, 2, 5, 1, 5, 3, 3, 1, 3], [2, 5, 4, 4, 3, 4, 3, 5, 2, 1]]
    const { test } = cronbach(items.map((values, i) => ({ name: `Frage ${i + 1}`, values })))
    expect(near(test.alpha, 0.8996145)).toBe(true)
    expect(test.sides.map(side => Math.round(side.alpha_without * 1e6) / 1e6)).toEqual([0.81485, 0.828221, 0.905709, 0.923259])
    expect(test.sides.map(side => Math.round(side.r_it * 1e6) / 1e6)).toEqual([0.922953, 0.903728, 0.688884, 0.625119])
    expect([test.items, test.n]).toEqual([4, 10])
    const two = cronbach([{ name: 'a', values: [1, 2, 3, 4, ''] }, { name: 'b', values: [2, 2, 3, 5, 5] }]).test
    expect(two.n).toBe(4)
    expect(two.sides[0].alpha_without).toBe(null)
    expect(cronbach([{ name: 'a', values: [1, 2] }, { name: 'b', values: [2, 1] }]).error).toEqual({ code: 'cronbach_too_few', params: { n: 2 } })
    expect(cronbach([{ name: 'a', values: [1, 2, 3] }]).error.code).toBe('choose_two_columns')
  })

  it('effect sizes and alpha in words (rules of thumb)', () => {
    expect([0.05, 0.2, -0.4, 0.6].map(value => effectWord('r', value))).toEqual(['tiny', 'small', 'medium', 'large'])
    expect([0.005, 0.03, 0.1, 0.2].map(value => effectWord('eta2', value))).toEqual(['tiny', 'small', 'medium', 'large'])
    expect(effectWord('r', NaN)).toBe(null)
    expect([0.95, 0.85, 0.72, 0.65, 0.3].map(alphaWord)).toEqual(['excellent', 'good', 'acceptable', 'questionable', 'poor'])
  })
})

describe('the "Test" block with the new tests', () => {
  it('the kinds, and which form each one needs', () => {
    expect(TEST_KINDS).toEqual(['welch', 'paired', 'mannwhitney', 'wilcoxon', 'anova', 'onesample', 'chi2', 'cronbach'])
    expect(GROUP_TESTS).toEqual(['welch', 'mannwhitney', 'anova'])
    expect(COLUMN_TESTS).toEqual(['paired', 'wilcoxon'])
    expect([newStep('test').mu, newStep('test').columns]).toEqual([0, []])
  })

  it('ANOVA takes every group of the column and says that it does not name the one that differs', () => {
    const table = plants()
    const result = applyStep(table, { ...newStep('test'), kind: 'anova', value: 'weight', group: 'group' })
    expect(result.table).toBe(table)
    expect(result.test.names).toEqual(['ctrl', 'trt1', 'trt2'])
    expect(result.warnings).toEqual([{ code: 'anova_which', params: {} }])
    const numbers = testTables(result.test, { side: 'Gruppe' })
    expect(numbers.sides.rows.map(row => row.name)).toEqual(['ctrl', 'trt1', 'trt2'])
    expect(keys(numbers.result)).toEqual(['f', 'df1', 'df2', 'p', 'eta2'])
    const one = { ...table, rows: table.rows.filter(row => row.group === 'ctrl') }
    expect(applyStep(one, { ...newStep('test'), kind: 'anova', value: 'weight', group: 'group' }).error).toEqual({ code: 'test_one_group', params: { n: 1 } })
  })

  it('Mann-Whitney: two groups by themselves, three ask which two; ties are named', () => {
    const table = plants()
    const base = { ...newStep('test'), kind: 'mannwhitney', value: 'weight', group: 'group' }
    expect(applyStep(table, base).error).toEqual({ code: 'test_choose_groups', params: { n: 3 } })
    const result = applyStep(table, { ...base, a: 'ctrl', b: 'trt2' })
    expect(result.test.kind).toBe('mannwhitney')
    expect(result.warnings).toEqual([])
    const numbers = testTables(result.test, { side: 'Gruppe' })
    expect(keys(numbers.sides)).toEqual(['name', 'n', 'median', 'mean', 'sd'])
    expect(keys(numbers.result)).toEqual(['u', 'p', 'rb'])
    const tied = { columns: table.columns, rows: [1, 2, 2, 3, 4].map((weight, i) => ({ subject: `a${i}`, group: 'a', weight }))
      .concat([2, 3, 4, 4, 5, 6].map((weight, i) => ({ subject: `b${i}`, group: 'b', weight }))) }
    expect(applyStep(tied, base).warnings.map(warning => warning.code)).toEqual(['test_small', 'test_ties'])
  })

  it('Wilcoxon: two columns; pairs without a difference are named', () => {
    const table = { columns: [text('subject'), number('one', 'Mittel 1'), number('two', 'Mittel 2')], rows: SLEEP_1.map((one, i) => ({ subject: `P${i}`, one, two: SLEEP_2[i] })) }
    const result = applyStep(table, { ...newStep('test'), kind: 'wilcoxon', first: 'one', second: 'two' })
    expect(result.test.names).toEqual(['Mittel 1', 'Mittel 2'])
    expect(result.test.keys).toEqual(['one', 'two'])
    expect(result.warnings).toEqual([{ code: 'test_ties', params: {} }, { code: 'test_zero_differences', params: { n: 1 } }])
    expect(keys(testTables(result.test).result)).toEqual(['w', 'n_used', 'p', 'rb'])
  })

  it('the paired tests name the people with a value in one column only', () => {
    const people = [...SLEEP_1.map((one, i) => ({ subject: `P${i}`, one, two: SLEEP_2[i] })), { subject: 'V0', one: 1 }, { subject: 'V9' }]
    const table = { columns: [text('subject'), number('one', 'A'), number('two', 'B')], rows: people }
    const warned = (kind) => applyStep(table, { ...newStep('test'), kind, first: 'one', second: 'two' }).warnings[0]
    expect(['paired', 'wilcoxon'].map(warned)).toEqual(Array(2).fill({ code: 'test_without_pair', params: { names: 'V0' } }))
    for (let i = 1; i < 8; i++) people.push({ subject: `V${i}`, two: i })
    expect(warned('paired')).toEqual({ code: 'test_without_pair_more', params: { names: 'V0, V1, V2, V3, V4', n: 3 } })
  })

  it('one group against a value: the default is 0; an empty field counts as 0', () => {
    const table = { columns: [text('subject'), number('rho', 'Zusammenhang')], rows: [0.31, -0.12, 0.45, 0.6, 0.22, -0.05, 0.38, 0.51, 0.09, 0.27].map((rho, i) => ({ subject: `P${i}`, rho })) }
    const result = applyStep(table, { ...newStep('test'), kind: 'onesample', value: 'rho' })
    expect(result.test.mu).toBe(0)
    expect(near(result.test.difference, 0.266)).toBe(true)
    expect(result.warnings).toEqual([])
    expect(applyStep(table, { ...newStep('test'), kind: 'onesample', value: 'rho', mu: '' }).test.mu).toBe(0)
    expect(near(applyStep(table, { ...newStep('test'), kind: 'onesample', value: 'rho', mu: '0,1' }).test.t, 2.2230371)).toBe(true)
    expect(applyStep(table, { ...newStep('test'), kind: 'onesample', value: 'rho', mu: 'null' }).error.code).toBe('enter_value')
    const numbers = testTables(result.test, { side: 'Spalte' })
    expect(numbers.sides.rows).toEqual([{ name: 'Zusammenhang', n: 10, mean: result.test.mean1, sd: result.test.sd1 }])
    expect(keys(numbers.result)).toEqual(['mu', 'difference', 'ci_low', 'ci_high', 't', 'df', 'p', 'd'])
  })

  it('chi squared: the table of counts, and a warning when a field expects fewer than five', () => {
    const rows = cases([[12, 5], [6, 14]], ['A', 'B'], ['ja', 'nein'])
    const table = { columns: [text('a', 'Gruppe'), text('b', 'Antwort')], rows }
    const result = applyStep(table, { ...newStep('test'), kind: 'chi2', first: 'a', second: 'b' })
    expect(result.warnings).toEqual([])
    const numbers = testTables(result.test, { side: 'Gruppe' })
    expect(numbers.sides.columns.map(column => column.label)).toEqual(['Gruppe', 'ja', 'nein', 'total'])
    expect(numbers.sides.rows).toEqual([{ name: 'A', c0: 12, c1: 5, total: 17 }, { name: 'B', c0: 6, c1: 14, total: 20 }])
    expect(keys(numbers.result)).toEqual(['chi2', 'df', 'p', 'v', 'n'])
    const few = { columns: table.columns, rows: cases([[3, 1], [1, 3]], ['A', 'B'], ['ja', 'nein']) }
    expect(applyStep(few, { ...newStep('test'), kind: 'chi2', first: 'a', second: 'b' }).warnings).toEqual([{ code: 'test_small', params: { n: 8 } }, { code: 'chi2_expected', params: { value: 2 } }])
    expect(applyStep(table, { ...newStep('test'), kind: 'chi2', first: 'a', second: 'a' }).error.code).toBe('choose_two_columns')
  })

  it('Cronbach\'s alpha: the questions as columns', () => {
    const items = [[4, 5, 3, 4, 2, 5, 3, 4, 1, 2], [3, 5, 3, 5, 2, 4, 2, 4, 2, 2], [4, 4, 2, 5, 1, 5, 3, 3, 1, 3]]
    const table = { columns: [number('q1', 'Frage 1'), number('q2', 'Frage 2'), number('q3', 'Frage 3'), text('note')], rows: items[0].map((unused, i) => ({ q1: items[0][i], q2: items[1][i], q3: items[2][i], note: '' })) }
    const result = applyStep(table, { ...newStep('test'), kind: 'cronbach', columns: ['q1', 'q2', 'q3', 'q1'] })
    expect(result.test.items).toBe(3)
    expect(near(result.test.alpha, 0.9232595)).toBe(true)
    expect(result.warnings).toEqual([])
    const numbers = testTables(result.test, { side: 'Frage' })
    expect(keys(numbers.sides)).toEqual(['name', 'r_it', 'alpha_without'])
    expect(numbers.sides.rows.map(row => row.name)).toEqual(['Frage 1', 'Frage 2', 'Frage 3'])
    expect(keys(numbers.result)).toEqual(['alpha', 'items', 'n'])
    expect(applyStep(table, { ...newStep('test'), kind: 'cronbach', columns: ['q1'] }).error.code).toBe('choose_two_columns')
    expect(applyStep(table, { ...newStep('test'), kind: 'cronbach', columns: ['q1', 'note'] }).error.code).toBe('not_a_number')
  })
})
