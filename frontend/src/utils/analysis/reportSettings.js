import {
  ALL_BANDS, ERROR_BARS, FILTERS_WITHOUT_VALUE, GROUPED, JOIN_HOW, PRACTICE_TABLES, RESHAPE_KINDS, excludeBuffer
} from '@/utils/analysis'
import { shownNumber } from '@/utils/numberText'
import { isGiven } from '@/utils/values'

const isSignal = (kind) => kind === 'heartrate' || kind === 'eeg'
const settingText = (value) => (Array.isArray(value) ? value.join(', ') : shownNumber(value))
const oneOf = (value, allowed) => (allowed.includes(value) ? value : allowed[0])

function wordsOf (say) {
  const { t } = say
  const column = (key) => (key ? say.column(key) || key : '-')
  const named = (label, value) => `${String(label).replace(/\s*[?:]\s*$/, '')}: ${value}`
  return {
    say, t, column, named,
    columns: (keys) => (keys || []).map(column).join(', ') || '-',
    line: (key, value) => named(t(key), value),
    pair: (key, value) => `${t(key)}: ${value}`
  }
}

const studyLines = (source, eventId, { say, line, t }) => {
  const { kind } = source
  const exclude = String(source.exclude || '').trim()
  const band = source.band === ALL_BANDS ? t('builder.source.all_bands') : say.band(source.band) || source.band
  return [
    line('analysis.study', say.study(eventId) || '-'),
    source.group && line('builder.columns.group', say.group(source.group) || source.group),
    source.page_group && line('analysis.phase', say.phase(source.page_group) || source.page_group),
    isSignal(kind) && line('builder.source.channel', String((Number(source.channel) || 0) + 1)),
    kind === 'eeg' && line('builder.source.band', band),
    kind === 'eeg' && source.relative !== false && t('builder.source.relative'),
    isSignal(kind) && exclude && line('builder.source.exclude', `${exclude} (± ${shownNumber(excludeBuffer(source))} s)`)
  ]
}

const runLines = ({ version, checksum, count, libraries = [], from }, { line, named }) => [
  line('builder.recording.report_version', [version, checksum, ...libraries].filter(Boolean).join(', ') || '-'),
  line('builder.recording.report_count', String(count)),
  ...Object.entries(from?.settings || {}).map(([key, value]) => named(key, settingText(value)))
]

const SOURCES = {
  practice: (source, eventId, { line, t }) => [
    line('builder.practice.which', t(`builder.practice.tables.${PRACTICE_TABLES.includes(source.practice) ? source.practice : 'answers'}`))
  ],
  addon: (source, eventId, { say, line }) => [
    line('builder.addons.which', say.addon(source.addon) || '-'),
    source.files?.length && line('builder.report.files', source.files.map(file => file.name).join(', '))
  ],
  recording: (source, eventId, words) => [
    words.line('builder.recording.which', words.say.addon(source.addon) || source.run?.addon || '-'),
    ...(source.run ? runLines(source.run, words) : []),
    ...(source.sample ? [words.line('analysis.study', words.t('builder.recording.sample'))] : studyLines(source, eventId, words))
  ]
}

const sourceLines = (source, eventId, words) => {
  const { say, line, t } = words
  if (source.kind === 'analysis') return [line('builder.join.analysis', say.analysis(source.recipe) || '-')]
  const read = SOURCES[source.kind] || studyLines
  return [line('builder.source.kind', t(`builder.source.kinds.${source.kind}`)), ...read(source, eventId, words)]
}

const COMPUTE = {
  reverse: (step, { pair }) => `${pair('builder.compute.low', shownNumber(step.low))} · ${pair('builder.compute.high', shownNumber(step.high))}`,
  mean: (step, { line }) => isGiven(step.min_valid) && line('builder.compute.min_valid', step.min_valid),
  rank: (step, { line, t }) => line('builder.compute.direction', t(`builder.compute.rank_${oneOf(step.direction, ['desc', 'asc'])}`)),
  baseline (step, { column, pair, t }) {
    const mode = t(`builder.compute.mode_${oneOf(step.mode, ['difference', 'percent'])}`)
    return `${pair('builder.compute.condition', column(step.condition))} = ${step.reference || '-'} · ${mode}`
  },
  bins: (step, { line }) => line('builder.compute.cuts', step.cuts || '-'),
  recode: (step, { line }) => line('builder.compute.map', step.map || '-')
}

const RESHAPE = {
  long: (step, { line, columns }) => [line('builder.reshape.columns', columns(step.columns))],
  unpack: (step, { say, line, column }) => [line('builder.reshape.list', say.above?.(step.value) || column(step.value))],
  wide: (step, { line, pair, column, columns }) => [
    `${pair('builder.reshape.names', column(step.names))} · ${pair('builder.reshape.value', column(step.value))}`,
    line('builder.reshape.by', columns(step.by))
  ]
}

const comparedColumns = (sign) => (step, { column }) => `${column(step.first)} ${sign} ${column(step.second)}`
const comparedGroups = (step, { pair, column }) => (
  `${pair('builder.test.value', column(step.value))} · ${pair('builder.test.group', column(step.group))}`)
const TESTS = {
  paired: comparedColumns('−'),
  wilcoxon: comparedColumns('−'),
  chi2: comparedColumns('×'),
  cronbach: (step, { line, columns }) => line('builder.test.items', columns(step.columns)),
  onesample: (step, { pair, column }) => (
    `${pair('builder.test.value', column(step.value))} · ${pair('builder.test.mu', isGiven(step.mu) ? shownNumber(step.mu) : 0)}`)
}

const chartColumns = (step, { pair, column }) => {
  if (step.kind === 'hist') return `${column(step.y)}${step.bins ? ` · ${pair('builder.chart.bins', step.bins)}` : ''}`
  const series = step.series ? ` · ${pair('builder.chart.series', column(step.series))}` : ''
  return `x: ${column(step.x)} · y: ${column(step.y)}${series}`
}

const BLOCKS = {
  source: (step, words) => sourceLines(step, step.event, words),
  filter (step, { t, column }) {
    const value = FILTERS_WITHOUT_VALUE.includes(step.op) ? '' : ` ${step.value}`
    return [`${column(step.column)} ${t(`builder.filter.ops.${step.op}`)}${value}`]
  },
  columns: (step, { say, t, line, column, columns }) => [
    line('builder.columns.keep', columns(step.keep)),
    ...Object.entries(step.rename || {})
      .filter(([key, name]) => (step.keep || []).includes(key) && String(name).trim())
      .map(([key, name]) => t('builder.columns.renamed', { from: say.above?.(key) || column(key), to: String(name).trim() }))
  ],
  compute: (step, words) => [
    words.line('builder.compute.kind', words.t(`builder.compute.kinds.${step.kind}`)),
    words.line('builder.compute.columns', words.columns(step.columns)),
    step.name && words.line('builder.compute.name', step.name),
    COMPUTE[step.kind]?.(step, words),
    GROUPED.includes(step.kind) && step.by?.length && words.line('builder.report.by', words.columns(step.by))
  ],
  reshape (step, words) {
    const kind = oneOf(step.kind, RESHAPE_KINDS)
    return [words.line('builder.reshape.kind', words.t(`builder.reshape.kinds.${kind}`)), ...RESHAPE[kind](step, words)]
  },
  summarize: (step, { t, line, column, columns }) => [
    line('builder.summarize.value', step.count ? t('builder.summarize.count_only') : column(step.value)),
    step.with && step.value && !step.count && line('builder.summarize.with', column(step.with)),
    line('builder.report.by', columns(step.by))
  ],
  join (step, words) {
    const { say, t, line, column } = words
    const pairs = (step.on || []).map(pair => `${column(pair.left)} = ${say.second?.(step, pair.right) || pair.right}`)
    return [
      ...sourceLines(step, step.event || say.sourceEvent, words),
      pairs.length && line('builder.join.on', pairs.join(', ')),
      line('builder.join.how', t(`builder.join.hows.${oneOf(step.how, JOIN_HOW)}`))
    ]
  },
  sort: (step, { t, column }) => [`${column(step.column)}, ${t(`builder.sort.${oneOf(step.direction, ['asc', 'desc'])}`)}`],
  chart: (step, words) => [
    words.line('builder.chart.kind', words.t(`builder.chart.kinds.${step.kind}`)),
    chartColumns(step, words),
    step.kind === 'means' && words.line('builder.chart.error', words.t(`builder.chart.errors.${oneOf(step.error, ERROR_BARS)}`))
  ],
  test: (step, words) => [
    words.line('builder.test.kind', words.t(`builder.test.kinds.${step.kind}`)), (TESTS[step.kind] || comparedGroups)(step, words)
  ],
  addon: (step, { say, line }) => [
    line('builder.blocks.addon.title', say.addon(step.addon) || '-'),
    ...Object.entries(step.settings || {}).filter(([, value]) => isGiven(value))
      .map(([key, value]) => `${key}: ${settingText(value)}`)
  ]
}

export function stepSettings (step, say) {
  return (BLOCKS[step.type]?.(step, wordsOf(say)) || []).filter(Boolean)
}
