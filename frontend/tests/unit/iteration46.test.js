import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import {
  BLOCK_ICONS, BLOCK_TYPES, CHART_KINDS, JOIN_KINDS, PRACTICE_TABLES, SMALL_SAMPLE, SOURCE_KINDS, TEST_KINDS, applyStep, effectSize, formatCell, joinTables, newStep,
  pairedTest, pearson, runSteps, scatterData, scatterTable, tCritical, tTwoSided, testGroups, testTables, welchTest
} from '@/utils/analysisBuilder'
import { TEMPLATES, practiceTable, templateSteps } from '@/utils/analysisExamples'
import { REPORT_PREVIEW_ROWS, buildReportHtml, reportTable } from '@/utils/analysisReport'
import { stepSettings } from '@/utils/reportSettings'
import { PICTURE_BACKGROUND, imageFileName } from '@/utils/chartImage'
import { chartColours, themed, withLightTheme } from '@/utils/chartTheme'
import {
  GUIDES, LAB_GUIDE_MAX, LAB_GUIDE_NEW, LAB_GUIDE_START, buildGuideHtml, checkLabGuide, isLabGuide, labGuideEntry, labGuideId, labGuideNumber,
  labGuideSource, readingMinutes, searchGuides
} from '@/utils/guides'
import { renderMarkdown } from '@/utils/markdown'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const read = (...parts) => fs.readFileSync(path.resolve(HERE, '..', '..', ...parts), 'utf8')
const locale = (name) => JSON.parse(read('src', 'locales', `${name}.json`))
const lookup = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)
const near = (value, wanted, digits = 6) => Math.abs(value - wanted) < 0.5 * 10 ** -digits

const SLEEP_1 = [0.7, -1.6, -0.2, -1.2, -0.1, 3.4, 3.7, 0.8, 0.0, 2.0]
const SLEEP_2 = [1.9, 0.8, 1.1, 0.1, -0.1, 4.4, 5.5, 1.6, 4.6, 3.4]
const WT = [2.620, 2.875, 2.320, 3.215, 3.440, 3.460, 3.570, 3.190, 3.150, 3.440]
const MPG = [21.0, 21.0, 22.8, 21.4, 18.7, 18.1, 14.3, 24.4, 22.8, 19.2]

const sleepTable = () => ({
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' }, { key: 'medicine', label: 'Mittel', type: 'text' },
    { key: 'extra', label: 'Mehr Schlaf (h)', type: 'number' }],
  rows: [...SLEEP_1.map((extra, i) => ({ subject: `P${i + 1}`, medicine: 'A', extra })), ...SLEEP_2.map((extra, i) => ({ subject: `P${i + 1}`, medicine: 'B', extra }))]
})
const wideTable = () => ({
  columns: [{ key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' }, { key: 'before', label: 'vorher', type: 'number' },
    { key: 'after', label: 'nachher', type: 'number' }],
  rows: SLEEP_1.map((before, i) => ({ subject: `P${i + 1}`, before, after: SLEEP_2[i] }))
})

describe('the t distribution (iteration 46)', () => {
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

describe('scatter plot with correlation (iteration 46)', () => {
  it('Pearson: weight and consumption of the first ten cars of mtcars', () => {
    const result = pearson(WT, MPG)
    expect(result.n).toBe(10)
    expect(near(result.r, -0.5991894)).toBe(true)
    expect(near(result.p, 0.0671539)).toBe(true)
    expect(near(result.slope, -4.2852244)).toBe(true)
    expect(near(result.intercept, 33.7741818)).toBe(true)
  })

  it('pairs with a gap do not count; too few pairs or no spread give no r', () => {
    expect(pearson([1, 2, '', 4, 5], [2, 4, 6, null, 10]).n).toBe(3)
    expect(pearson([1, 2], [1, 2]).r).toBe(null)
    expect(pearson([1, 1, 1], [1, 2, 3]).r).toBe(null)
    expect(pearson([1, 2, 3], [2, 4, 6]).r).toBe(1)
    expect(pearson([1, 2, 3], [2, 4, 6]).p).toBe(0)
  })

  it('the block: points per series, a fit for each and one for all; x must be a number', () => {
    const table = { columns: [{ key: 'wt', label: 'Gewicht', type: 'number' }, { key: 'mpg', label: 'Verbrauch', type: 'number' }, { key: 'am', label: 'Getriebe', type: 'text' }],
      rows: WT.map((wt, i) => ({ wt, mpg: MPG[i], am: i < 3 ? 'Hand' : 'Automatik' })) }
    expect(CHART_KINDS).toContain('scatter')
    const all = applyStep(table, { type: 'chart', kind: 'scatter', x: 'wt', y: 'mpg', series: '' })
    expect(all.table).toBe(table)
    expect(all.chart.kind).toBe('scatter')
    expect(all.chart.datasets.length).toBe(1)
    expect(all.chart.datasets[0].data.length).toBe(10)
    expect(near(all.chart.fits[0].r, -0.5991894)).toBe(true)
    expect(all.chart.fits[0].from).toBe(2.32)
    expect(all.chart.fits[0].to).toBe(3.57)
    expect(all.chart.all).toBe(null)

    const split = scatterData(table, { x: 'wt', y: 'mpg', series: 'am' })
    expect(split.datasets.map(set => set.label)).toEqual(['Hand', 'Automatik'])
    expect(split.fits.map(fit => fit.n)).toEqual([3, 7])
    expect(near(split.all.r, -0.5991894)).toBe(true)
    const numbers = scatterTable(split, { series: 'Getriebe', all: 'alle zusammen' })
    expect(numbers.columns.map(column => column.key)).toEqual(['series', 'n', 'r', 'r2', 'p', 'slope', 'intercept', 'rho', 'p_rho', 'tau', 'p_tau'])
    expect(numbers.rows.map(row => row.series)).toEqual(['Hand', 'Automatik', 'alle zusammen'])
    expect(near(numbers.rows[2].r2, 0.5991894 ** 2)).toBe(true)
    expect(scatterTable(all.chart).columns.map(column => column.key)).toEqual(['n', 'r', 'r2', 'p', 'slope', 'intercept', 'rho', 'p_rho', 'tau', 'p_tau'])

    expect(applyStep(table, { type: 'chart', kind: 'scatter', x: 'am', y: 'mpg', series: '' }).error.code).toBe('not_a_number')
  })

  it('a p value is never written as "0.00"; r and effect sizes get three digits', () => {
    expect(formatCell(0.002833, 'number', { format: 'p' })).toBe('0.003')
    expect(formatCell(0.00002, 'number', { format: 'p' })).toBe('< 0.001')
    expect(formatCell(-0.5991894, 'number', { digits: 3 })).toBe('-0.599')
    expect(formatCell(12.345, 'number')).toBe('12.35')
    expect(formatCell(10, 'number', { digits: 3 })).toBe('10')
    const p = scatterTable(scatterData({ columns: [], rows: [] }, { x: 'a', y: 'b' })).columns.find(column => column.key === 'p')
    expect(p.format).toBe('p')
  })
})

describe('t tests (iteration 49) - the numbers a statistics program gives', () => {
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
    table.rows.push({ subject: 'P11', medicine: 'C', extra: 1 }, { subject: 'P12', medicine: 'C', extra: 2 })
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

  it('several tests in one analysis are named at every test', () => {
    const one = { ...newStep('test'), value: 'extra', group: 'medicine' }
    const results = runSteps(sleepTable(), [newStep('source'), one, { ...one, id: 'second' }])
    expect(results[1].warnings).toEqual([{ code: 'test_many', params: { n: 2 } }])
    expect(results[2].warnings).toEqual([{ code: 'test_many', params: { n: 2 } }])
    expect(runSteps(sleepTable(), [newStep('source'), one])[1].warnings).toEqual([])
  })

  it('effect sizes in words follow Cohen', () => {
    expect([0.1, -0.3, 0.6, -1.2].map(effectSize)).toEqual(['tiny', 'small', 'medium', 'large'])
    expect(effectSize(NaN)).toBe(null)
  })
})

describe('the new blocks are known everywhere (iterations 46-49)', () => {
  it('the block "test" has an icon, texts in both languages, and the server accepts it', () => {
    expect(BLOCK_TYPES).toContain('test')
    expect(BLOCK_ICONS.test).toBeTruthy()
    const server = read('..', 'backend', 'eeg_api', 'views', 'analysis_builder.py')
    const types = /STEP_TYPES = \(([^)]*)\)/.exec(server)[1]
    for (const type of [...BLOCK_TYPES, 'source', 'addon']) expect(types, type).toContain(`'${type}'`)
    const missing = []
    const keys = ['builder.blocks.test.title', 'builder.blocks.test.desc', 'builder.test.kind', 'builder.test.value', 'builder.test.group', 'builder.test.first',
      'builder.test.second', 'builder.test.side_a', 'builder.test.side_b', 'builder.test.column', 'builder.chart.kinds.scatter', 'builder.chart.x_scatter',
      'builder.chart.note_scatter', 'builder.chart.scatter_numbers', 'builder.chart.all', 'builder.chart.save_image', 'builder.join.kind_analysis',
      'builder.join.analysis', 'builder.join.note_analysis', 'builder.report.download', 'builder.report.hint', 'builder.report.meta', 'builder.report.intro',
      'builder.report.result', 'builder.report.footer', 'builder.report.files', 'builder.report.by',
      ...TEST_KINDS.flatMap(kind => [`builder.test.kinds.${kind}`, `builder.test.notes.${kind}`, `builder.test.sentence.${kind}`]),
      ...['yes', 'no'].map(name => `builder.test.verdict.${name}`), ...['tiny', 'small', 'medium', 'large'].map(name => `builder.test.size.${name}`),
      ...['r', 'r2', 'p', 'slope', 'intercept', 'difference', 'ci_low', 'ci_high', 't', 'df', 'd', 'dz'].map(name => `builder.stats.${name}`),
      ...['join_choose_analysis', 'join_analysis_gone', 'join_analysis_empty', 'join_analysis_failed', 'join_nested', 'test_too_few', 'test_no_spread',
        'test_choose_groups', 'test_group_gone'].map(name => `builder.errors.${name}`),
      ...['test_small', 'test_repeated', 'test_many'].map(name => `builder.warnings.${name}`)]
    for (const language of ['de', 'en']) {
      const data = locale(language)
      for (const key of keys) if (!lookup(data, key)) missing.push(`${language}: ${key}`)
    }
    expect(missing).toEqual([])
  })

  it('a join block may take another saved analysis as its second table', () => {
    expect(JOIN_KINDS).toEqual(['answers', 'heartrate', 'eeg', 'analysis', 'practice'])
    expect(newStep('join').recipe).toBe('')
    expect(read('src', 'composables', 'builder', 'useSecondTables.js')).toContain("fail('join_nested')")
    expect(read('src', 'components', 'domain', 'builder', 'JoinBlock.vue')).toContain('data-testid="builder-join-analysis"')
  })
})

describe('a chart as a picture file (iteration 46)', () => {
  it('the file name is one Windows accepts', () => {
    expect(imageFileName('Boxplot: Müdigkeit / Gruppe')).toBe('Boxplot - Müdigkeit - Gruppe.png')
    expect(imageFileName('  a<b>|c?*  ')).toBe('a - b - c.png')
    expect(imageFileName('')).toBe('Diagramm.png')
    expect(imageFileName('Meine Analyse', 'html')).toBe('Meine Analyse.html')
    expect(imageFileName('x'.repeat(200)).length).toBe(84)
  })

  it('both kinds of chart offer the button, and nothing is sent anywhere', () => {
    for (const name of ['BuilderChart.vue', 'BuilderBoxplot.vue']) {
      const source = read('src', 'components', 'domain', name)
      expect(source, name).toContain('data-testid="chart-save"')
      expect(source, name).toContain('@/utils/chartImage')
      expect(source, name).toContain('withLightTheme(')
      expect(source, name).toContain('registerPicture(')
    }
    expect(PICTURE_BACKGROUND).toBe('#ffffff')
    expect(read('src', 'composables', 'builder', 'useBuilderReport.js')).toContain('picturesIn(')
    const source = read('src', 'utils', 'chartImage.js')
    expect(source).not.toMatch(/fetch\(|XMLHttpRequest|api\./)
  })
})

describe('a whole analysis as one report file (iteration 47)', () => {
  const table = { columns: [{ key: 'name', label: 'Name <b>', type: 'text' }, { key: 'p', label: 'p', type: 'number', format: 'p' }],
    rows: Array.from({ length: 12 }, (unused, i) => ({ name: `Zeile ${i + 1} & mehr`, p: i ? 0.0421 : 0.00001 })) }

  it('a table shows the first rows, says how many are left, and escapes every cell', () => {
    const html = reportTable(table, { texts: { more: (n) => `… ${n} weitere Zeilen`, empty: 'Keine Zeilen.' } })
    expect((html.match(/<tr>/g) || []).length).toBe(1 + REPORT_PREVIEW_ROWS)
    expect(html).toContain('… 4 weitere Zeilen')
    expect(html).toContain('Name &lt;b&gt;')
    expect(html).toContain('Zeile 1 &amp; mehr')
    expect(html).toContain('&lt; 0.001')
    expect(html).toContain('<td class="num">0.042</td>')
    expect(reportTable({ ...table, rows: [] }, { texts: { empty: 'Keine Zeilen.' } })).toContain('Keine Zeilen.')
    expect(reportTable(table, { limit: 300 })).not.toContain('class="more"')
  })

  it('what was set in a block is said in the words of the app', () => {
    const say = { t: (key) => key, column: (key) => ({ extra: 'Mehr Schlaf', medicine: 'Mittel', subject: 'Proband' }[key] || ''), study: () => 'Schlafstudie', group: () => '',
      phase: () => '', addon: () => 'LabChart', analysis: () => 'Herzfrequenz pro Person', band: () => 'Alpha (8 bis 13 Hz)', sourceEvent: '3' }
    expect(stepSettings({ type: 'filter', column: 'medicine', op: 'eq', value: 'A' }, say)).toEqual(['Mittel builder.filter.ops.eq A'])
    expect(stepSettings({ type: 'filter', column: 'medicine', op: 'filled', value: '' }, say)).toEqual(['Mittel builder.filter.ops.filled'])
    expect(stepSettings({ type: 'test', kind: 'welch', value: 'extra', group: 'medicine' }, say))
      .toEqual(['builder.test.kind: builder.test.kinds.welch', 'builder.test.value: Mehr Schlaf · builder.test.group: Mittel'])
    expect(stepSettings({ type: 'chart', kind: 'scatter', x: 'extra', y: 'extra', series: 'medicine' }, say)[1]).toBe('x: Mehr Schlaf · y: Mehr Schlaf · builder.chart.series: Mittel')
    expect(stepSettings({ type: 'source', kind: 'eeg', event: '3', channel: 2, band: 'alpha', relative: true }, say))
      .toEqual(['builder.source.kind: builder.source.kinds.eeg', 'analysis.study: Schlafstudie', 'builder.source.channel: 3', 'builder.source.band: Alpha (8 bis 13 Hz)',
        'builder.source.relative'])
    expect(stepSettings({ type: 'join', kind: 'analysis', recipe: '7', on: [{ left: 'subject', right: 'subject' }], how: 'inner' }, say))
      .toEqual(['builder.join.analysis: Herzfrequenz pro Person', 'builder.join.on: Proband = subject', 'builder.join.how: builder.join.hows.inner'])
    expect(stepSettings({ type: 'summarize', by: ['medicine'], value: 'extra', count: false }, say))
      .toEqual(['builder.summarize.value: Mehr Schlaf', 'builder.report.by: Mittel'])
    expect(stepSettings({ type: 'sort', column: 'extra', direction: 'desc' }, { ...say, t: () => 'Was wird verglichen?' })).toEqual(['Mehr Schlaf, Was wird verglichen?'])
    expect(stepSettings({ type: 'columns', keep: ['extra'] }, { ...say, t: () => 'Welche Spalten?' })).toEqual(['Welche Spalten: Mehr Schlaf'])
    for (const type of [...BLOCK_TYPES, 'source', 'addon']) expect(stepSettings(newStep(type), say).length > 0, type).toBe(true)
  })

  it('the report is one self-contained file: nothing is loaded, texts are escaped, pictures are inside', () => {
    const html = buildReportHtml({
      title: 'Schlaf <script>alert(1)</script>', description: 'Zeile 1\nZeile 2', language: 'de', meta: 'Erstellt am 24. November 2026', intro: 'Hinweis',
      steps: [
        { number: 1, title: 'Daten', settings: ['Studie: Schlaf & Traum'], tables: [{ caption: '12 Zeilen', html: reportTable(table) }], hints: ['Hinweis <i>'] },
        { number: 2, title: 'Diagramm', settings: [], images: [{ src: 'data:image/png;base64,AAAA', alt: 'Boxplot: a / b' }], tables: [] },
        { number: 3, title: 'Test', settings: [], sentences: ['t(9) = -4.06, p = 0.003'], tables: [] },
        { number: 4, title: 'Filter', settings: [], error: 'Bitte eine Spalte wählen.' },
        { number: 5, title: 'Sortieren', settings: [], skipped: true }
      ],
      result: { title: 'Ergebnis', caption: '12 Zeilen', html: reportTable(table, { limit: 300 }) },
      footer: 'EEG Framework · Version 0.52.0', texts: { skipped: 'Wartet auf den Baustein darüber.' }
    })
    expect(html.startsWith('<!DOCTYPE html>')).toBe(true)
    expect(html).toContain('<html lang="de">')
    expect(html).not.toContain('<script')
    expect(html).toContain('Schlaf &lt;script&gt;alert(1)&lt;/script&gt;')
    expect(html).toContain('Zeile 1<br>Zeile 2')
    expect(html).toContain('Studie: Schlaf &amp; Traum')
    expect(html).toContain('Hinweis &lt;i&gt;')
    expect(html).toContain('<img src="data:image/png;base64,AAAA" alt="Boxplot: a / b">')
    expect(html).toContain('t(9) = -4.06, p = 0.003')
    expect(html).toContain('<p class="problem">Bitte eine Spalte wählen.</p>')
    expect(html).toContain('Wartet auf den Baustein darüber.')
    expect(html).toContain('EEG Framework · Version 0.52.0')
    expect(html).not.toMatch(/(src|href)="(?!data:)/)
    expect(html).not.toMatch(/url\(/)
    expect(html).toContain('@media print')
  })
})

describe('guides the lab writes itself (iteration 50)', () => {
  it('a guide of the lab has an address of its own that no guide of the program can have', () => {
    expect(labGuideId(12)).toBe('labor-12')
    expect(isLabGuide('labor-12')).toBe(true)
    expect(labGuideNumber('labor-12')).toBe(12)
    for (const id of ['labor-', 'labor-x', 'erste-studie', LAB_GUIDE_NEW, '', null]) expect(isLabGuide(id), String(id)).toBe(false)
    expect(labGuideNumber('erste-studie')).toBe(null)
    for (const guide of GUIDES) expect(isLabGuide(guide.id) || guide.id === LAB_GUIDE_NEW, guide.id).toBe(false)
  })

  it('the title stands on top unless the text has one; the entry of the list says how long reading takes', () => {
    expect(labGuideSource({ title: ' Hauben ', text: '## Wo?\n\nSchrank B 2' })).toBe('# Hauben\n\n## Wo?\n\nSchrank B 2')
    expect(labGuideSource({ title: 'Hauben', text: '# Eigener Titel\n\nText' })).toBe('# Eigener Titel\n\nText')
    expect(readingMinutes('')).toBe(1)
    expect(readingMinutes(Array(181).fill('Wort').join(' '))).toBe(2)
    const entry = labGuideEntry({ id: 3, title: 'Hauben', summary: 'Schrank B 2', text: 'Im Schrank.', published: false, changed_by_name: 'chef', changed_at: '2026-11-24T10:00:00Z' })
    expect(entry.id).toBe('labor-3')
    expect(entry.lab).toBe(true)
    expect(entry.draft).toBe(true)
    expect(entry.minutes).toBe(1)
    expect(entry.text).toBe('Schrank B 2')
    expect(searchGuides([entry], 'schrank').length).toBe(1)
    expect(searchGuides([entry], 'keller').length).toBe(0)
  })

  it('what is missing is named before the server is asked; the limit is the server\'s', () => {
    expect(checkLabGuide({ title: '', text: '' })).toEqual(['title_missing', 'text_missing'])
    expect(checkLabGuide({ title: 'T', text: 'x'.repeat(LAB_GUIDE_MAX) })).toEqual([])
    expect(checkLabGuide({ title: 'T', text: 'x'.repeat(LAB_GUIDE_MAX + 1) })).toEqual(['too_long'])
    const server = read('..', 'backend', 'eeg_api', 'views', 'lab_guides.py')
    expect(Number(/MAX_TEXT = ([\d_]+)/.exec(server)[1].replace(/_/g, ''))).toBe(LAB_GUIDE_MAX)
    expect(read('..', 'backend', 'eeg_api', 'permission_check.py')).toContain("'lab-guides': {'area': 'guides', 'public_read': True}")
    expect(server).not.toContain('is_admin')
    const page = read('src', 'views', 'GuidesView.vue')
    expect(page).toContain("const canWrite = computed(() => auth.can('guides', 'edit'))")
    expect(page).toContain("const canDelete = computed(() => auth.can('guides', 'delete'))")
    for (const language of ['de', 'en']) {
      expect(Boolean(lookup(locale(language), 'auth.areas.guides')), language).toBe(true)
      expect(Boolean(lookup(locale(language), 'auth.area_desc.guides')), language).toBe(true)
    }
  })

  it('the start for a new guide exists in both languages with the same outline and renders', () => {
    const outline = (text) => text.split('\n').filter(line => /^#{1,3} /.test(line)).map(line => line.match(/^#+/)[0])
    expect(outline(LAB_GUIDE_START.de)).toEqual(outline(LAB_GUIDE_START.en))
    for (const language of ['de', 'en']) {
      const html = renderMarkdown(labGuideSource({ title: 'T', text: LAB_GUIDE_START[language] })).map(section => section.html).join('')
      expect(html, language).toContain('<table')
      expect(html, language).toContain('<blockquote')
      expect(html, language).toContain('<ol')
    }
  })

  it('a text of the lab is never run: what looks like HTML is shown as text, in the page and in the file', () => {
    const sections = renderMarkdown(labGuideSource({ title: 'T <img src=x onerror=alert(1)>', text: '<script>alert(1)</script>\n\n[klick](javascript:alert(1))' }))
    const html = sections.map(section => section.html).join('')
    expect(html).not.toMatch(/<script|<img|href="javascript/i)
    expect(html).toContain('&lt;script&gt;')
    const file = buildGuideHtml({ title: 'T', sections, language: 'de', footer: 'Anleitung des Labors' })
    expect(file).not.toMatch(/<script|<img|javascript:alert\(1\)"/i)
  })

  it('the texts of the form exist in both languages', () => {
    const keys = ['heading', 'hint', 'hint_writer', 'new', 'empty', 'draft', 'changed', 'origin', 'new_title', 'edit_title', 'form_hint', 'title_label',
      'summary_label', 'text_label', 'length', 'help_title', 'help_write', 'help_get', 'preview', 'published', 'file_footer',
      ...['heading', 'list', 'steps', 'bold', 'note', 'table', 'link'].map(name => `help.${name}`),
      ...['title_missing', 'text_missing', 'too_long'].map(name => `problems.${name}`)].map(name => `guides.lab.${name}`)
    const missing = []
    for (const language of ['de', 'en']) for (const key of keys) if (!lookup(locale(language), key)) missing.push(`${language}: ${key}`)
    expect(missing).toEqual([])
  })
})

describe('the example "join" and its practice data (iteration 51)', () => {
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
    expect(steps[1].id).toBe('uebung')
    const results = runSteps(practiceTable('answers'), steps, { join: (step, table) => joinTables(table, practiceTable(step.practice), step) })
    expect(results[1].warnings).toEqual([{ code: 'join_matched', params: { matched: 20, total: 20 } }])
    expect(results[1].table.columns.map(column => column.key)).toEqual(['subject', 'group', 'stress_before', 'stress_after', 'tired', 'j_uebung_pulse_rest',
      'j_uebung_pulse_task'])
    expect(near(results[2].chart.fits[0].r, 0.7052919)).toBe(true)
    expect(results[3].chart.boxes.map(box => box.x)).toEqual(['Entspannung', 'Kontrolle'])
    expect(results[4].error.code).toBe('choose_column')
    const tested = applyStep(results[3].table, { ...steps[4], value: 'j_uebung_pulse_task' })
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

describe('charts in the light and in the dark theme (iteration 53)', () => {
  const colours = { text: '#8a97a8', strong: '#e6edf5', grid: '#253040', surface: '#121821' }

  it('labels, titles, grid and legend take the colours of the theme; what a chart set itself stays', () => {
    const options = themed({
      responsive: true,
      scales: { x: { title: { display: true, text: 'Zeit' }, ticks: { maxTicksLimit: 12 } }, y: { grid: { color: 'rgba(148, 163, 184, 0.25)' } } },
      plugins: { legend: { display: true, position: 'bottom' }, tooltip: { enabled: true } }
    }, colours)
    expect(options.responsive).toBe(true)
    expect(options.color).toBe('#8a97a8')
    expect(options.scales.x.ticks.color).toBe('#8a97a8')
    expect(options.scales.x.ticks.maxTicksLimit).toBe(12)
    expect(options.scales.x.title.color).toBe('#e6edf5')
    expect(options.scales.x.title.text).toBe('Zeit')
    expect(options.scales.x.grid.color).toBe('#253040')
    expect(options.scales.y.grid.color).toBe('rgba(148, 163, 184, 0.25)')
    expect(options.plugins.legend.labels.color).toBe('#e6edf5')
    expect(options.plugins.legend.position).toBe('bottom')
    expect(options.plugins.tooltip.enabled).toBe(true)
    expect(Object.keys(themed({}, colours).scales)).toEqual([])
  })

  it('without a browser the colours are the light ones, and a missing element changes nothing', () => {
    expect(chartColours().surface).toBe('#ffffff')
    expect(withLightTheme(null, () => 7)).toBe(7)
  })

  it('an element is light only while the work runs - also when the work fails', () => {
    const attributes = new Map()
    const element = { getAttribute: (name) => (attributes.has(name) ? attributes.get(name) : null), setAttribute: (name, value) => attributes.set(name, value),
      removeAttribute: (name) => attributes.delete(name) }
    expect(withLightTheme(element, () => element.getAttribute('data-force-theme'))).toBe('light')
    expect(element.getAttribute('data-force-theme')).toBe(null)
    let failed = false
    try { withLightTheme(element, () => { throw new Error('x') }) } catch { failed = true }
    expect(failed).toBe(true)
    expect(element.getAttribute('data-force-theme')).toBe(null)
  })

  it('every chart of the app uses the colours of the theme, and the light tokens can be forced for a part of the page', () => {
    for (const file of [['components', 'domain', 'BuilderChart.vue'], ['components', 'domain', 'BiosignalChart.vue'],
      ['components', 'domain', 'lsl', 'XdfViewerModal.vue']]) {
      const source = read('src', ...file)
      expect(source, file.join('/')).toContain('useChartColours()')
      expect(source, file.join('/')).toContain('themed(')
    }
    expect(read('src', 'assets', 'styles', 'base', 'variables.css')).toContain(':root, [data-force-theme="light"] {')
    expect(read('src', 'composables', 'useTheme.js')).toContain("theme.value = dark ? 'dark' : 'light'")
  })
})
