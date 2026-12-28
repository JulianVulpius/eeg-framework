import { describe, expect, it } from 'vitest'
import i18n from '@/i18n'
import { ALL_BANDS, BLOCK_TYPES, newStep } from '@/utils/analysis'
import { buildReportHtml, REPORT_PREVIEW_ROWS, reportTable } from '@/utils/analysis/analysisReport'
import { stepSettings } from '@/utils/analysis/reportSettings'
import { formatAnswer } from '@/utils/forms/metadataValues'

i18n.global.locale.value = 'de'

describe('Long add-on data in reports', () => {
  it('summarises long JSON answers and keeps short ones', () => {
    const t = (key, params) => `${key}:${params.n}`
    const trials = JSON.stringify(Array.from({ length: 40 }, (_, i) => ({ trial: i + 1, rt_ms: 300 + i })))
    expect(formatAnswer('JSON', trials, t)).toBe('views.report.json_list:40')
    expect(formatAnswer('JSON', '{"a":1}', t)).toBe('{"a":1}')
    expect(formatAnswer('JSON', JSON.stringify({ text: 'x'.repeat(200), b: 2 }), t)).toBe('views.report.json_object:2')
  })
})

describe('a whole analysis as one report file', () => {
  const table = { columns: [{ key: 'name', label: 'Name <b>', type: 'text' }, { key: 'p', label: 'p', type: 'number', format: 'p' }],
    rows: Array.from({ length: 12 }, (unused, i) => ({ name: `Zeile ${i + 1} & mehr`, p: i ? 0.0421 : 0.00001 })) }

  it('a table shows the first rows, says how many are left, and escapes every cell', () => {
    const html = reportTable(table, { texts: { more: (n) => `… ${n} weitere Zeilen`, empty: 'Keine Zeilen.' } })
    expect((html.match(/<tr>/g) || []).length).toBe(1 + REPORT_PREVIEW_ROWS)
    expect(html).toContain('… 4 weitere Zeilen')
    expect(html).toContain('Name &lt;b&gt;')
    expect(html).toContain('Zeile 1 &amp; mehr')
    expect(html).toContain('&lt; 0,001')
    expect(html).toContain('<td class="num">0,042</td>')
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
        { number: 1, title: 'Daten', settings: ['Studie: Schlaf & Traum'], tables: [{ caption: '12 Zeilen', html: reportTable(table) }], hints: [{ text: 'Hinweis <i>' }, { text: 'p stimmt nicht', isWrongP: true }] },
        { number: 2, title: 'Diagramm', settings: [], images: [{ src: 'data:image/png;base64,AAAA', alt: 'Boxplot: a / b' }], tables: [] },
        { number: 3, title: 'Test', settings: [], sentences: ['t(9) = -4.06, p = 0.003'], tables: [] },
        { number: 4, title: 'Filter', settings: [], error: 'Bitte eine Spalte wählen.' },
        { number: 5, title: 'Sortieren', settings: [], skipped: true }
      ],
      result: { title: 'Ergebnis', caption: '12 Zeilen', html: reportTable(table, { limit: 300 }) },
      footer: 'EEG Framework · Version 0.52.0', texts: { skipped: 'Wartet auf den Baustein darüber.' }
    })
    expect(html.startsWith('<!DOCTYPE html>')).toBe(true)
    expect(html).toContain('<li>Hinweis &lt;i&gt;</li><li class="wrong-p">p stimmt nicht</li>')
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

describe('the new parts are known everywhere', () => {
  it('the report says what was set in the new blocks', () => {
    const names = { subject: 'Proband', label: 'Stimulus', value: 'Alpha', q1: 'Frage 1', q2: 'Frage 2' }
    const say = { t: (key) => key, column: (key) => names[key] || '', above: (key) => names[key] || '', study: () => '', group: () => '', phase: () => '',
      addon: () => '', analysis: () => '', band: () => '' }
    expect(stepSettings({ type: 'reshape', kind: 'wide', by: ['subject'], names: 'label', value: 'value' }, say))
      .toEqual(['builder.reshape.kind: builder.reshape.kinds.wide', 'builder.reshape.names: Stimulus · builder.reshape.value: Alpha', 'builder.reshape.by: Proband'])
    expect(stepSettings({ type: 'reshape', kind: 'long', columns: ['q1', 'q2'] }, say))
      .toEqual(['builder.reshape.kind: builder.reshape.kinds.long', 'builder.reshape.columns: Frage 1, Frage 2'])
    expect(stepSettings({ type: 'compute', kind: 'baseline', columns: ['value'], by: ['subject'], condition: 'label', reference: 'Ruhe', mode: 'percent' }, say))
      .toEqual(['builder.compute.kind: builder.compute.kinds.baseline', 'builder.compute.columns: Alpha',
        'builder.compute.condition: Stimulus = Ruhe · builder.compute.mode_percent', 'builder.report.by: Proband'])
    expect(stepSettings({ type: 'compute', kind: 'rank', columns: ['value'], by: [], direction: 'asc' }, say)[2]).toBe('builder.compute.direction: builder.compute.rank_asc')
    const sayNames = { ...say, t: (key, params) => (params ? `${key}(${params.from}|${params.to})` : key) }
    expect(stepSettings({ type: 'columns', keep: ['value'], rename: { value: 'Alpha (relativ)', label: 'weg' } }, sayNames))
      .toEqual(['builder.columns.keep: Alpha', 'builder.columns.renamed(Alpha|Alpha (relativ))'])
    expect(stepSettings({ type: 'filter', column: 'value', op: 'inlier', value: '' }, say)).toEqual(['Alpha builder.filter.ops.inlier'])
    expect(stepSettings({ type: 'summarize', by: ['subject'], value: 'value', with: 'q1', count: false }, say))
      .toEqual(['builder.summarize.value: Alpha', 'builder.summarize.with: Frage 1', 'builder.report.by: Proband'])
    expect(stepSettings({ type: 'chart', kind: 'means', x: 'label', y: 'value', series: '', error: 'ci' }, say))
      .toEqual(['builder.chart.kind: builder.chart.kinds.means', 'x: Stimulus · y: Alpha', 'builder.chart.error: builder.chart.errors.ci'])
    expect(stepSettings({ type: 'chart', kind: 'hist', y: 'value', bins: 8 }, say)).toEqual(['builder.chart.kind: builder.chart.kinds.hist', 'Alpha · builder.chart.bins: 8'])
    expect(stepSettings({ type: 'test', kind: 'cronbach', columns: ['q1', 'q2'] }, say)[1]).toBe('builder.test.items: Frage 1, Frage 2')
    expect(stepSettings({ type: 'test', kind: 'chi2', first: 'label', second: 'subject' }, say)[1]).toBe('Stimulus × Proband')
    expect(stepSettings({ type: 'test', kind: 'onesample', value: 'value', mu: '' }, say)[1]).toBe('builder.test.value: Alpha · builder.test.mu: 0')
    expect(stepSettings({ type: 'compute', kind: 'reverse', columns: ['q1'], low: 0.5, high: 5 }, say)).toContain('builder.compute.low: 0,5 · builder.compute.high: 5')
    expect(stepSettings({ type: 'addon', settings: { faktor: 1.5, namen: ['A', 'B'], leer: '' } }, say).slice(1)).toEqual(['faktor: 1,5', 'namen: A, B'])
    expect(stepSettings({ type: 'test', kind: 'wilcoxon', first: 'q1', second: 'q2' }, say)[1]).toBe('Frage 1 − Frage 2')
    expect(stepSettings({ type: 'source', kind: 'eeg', event: '3', channel: 0, band: ALL_BANDS, relative: false, exclude: ' Störung ', exclude_buffer: 2.5 }, say))
      .toEqual(['builder.source.kind: builder.source.kinds.eeg', 'analysis.study: -', 'builder.source.channel: 1', 'builder.source.band: builder.source.all_bands',
        'builder.source.exclude: Störung (± 2,5 s)'])
    for (const type of [...BLOCK_TYPES, 'source', 'addon']) expect(stepSettings(newStep(type), say).length > 0, type).toBe(true)
  })
})
