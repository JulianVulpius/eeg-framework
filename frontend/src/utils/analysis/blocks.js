export const SOURCE_KINDS = ['answers', 'heartrate', 'eeg', 'recording', 'addon', 'practice']
export const BLOCK_TYPES = ['filter', 'columns', 'compute', 'reshape', 'summarize', 'join', 'sort', 'chart', 'test']
export const BLOCK_ICONS = {
  source: 'table', filter: 'filter', columns: 'columns', compute: 'calc', reshape: 'swap', summarize: 'sigma', join: 'join',
  sort: 'sort', chart: 'chart', test: 'scale', addon: 'puzzle'
}
export const JOIN_KINDS = ['answers', 'heartrate', 'eeg', 'analysis', 'practice']
export const JOIN_HOW = ['left', 'inner']
export const PRACTICE_TABLES = ['answers', 'pulse', 'rest', 'stimuli', 'demo', 'demo_long']
export const TEST_KINDS = ['welch', 'paired', 'mannwhitney', 'wilcoxon', 'anova', 'onesample', 'chi2', 'cronbach']
export const GROUP_TESTS = ['welch', 'mannwhitney', 'anova']
export const COLUMN_TESTS = ['paired', 'wilcoxon']
export const RANK_TESTS = ['mannwhitney', 'wilcoxon']
export const SIGNIFICANT = 0.05
export const WRONG_P = ['test_same_people', 'test_same_people_anova', 'test_repeated', 'chi2_repeated', 'scatter_repeated', 'scatter_repeated_all']
export const FILTER_OPS = ['eq', 'ne', 'gt', 'ge', 'lt', 'le', 'contains', 'empty', 'filled', 'inlier']
export const FILTERS_WITHOUT_VALUE = ['empty', 'filled', 'inlier']
export const COMPUTE_KINDS = [
  'mean', 'sum', 'difference', 'ratio', 'reverse', 'zscore', 'rank', 'baseline', 'bins', 'recode', 'outlier'
]
export const GROUPED = ['zscore', 'rank', 'baseline', 'outlier']
export const RESHAPE_KINDS = ['wide', 'long', 'unpack']
export const STATS = ['n', 'mean', 'sd', 'se', 'median', 'min', 'max']
export const PAIR_STATS = ['n', 'r', 'rho', 'tau']
export const CHART_KINDS = ['bar', 'line', 'box', 'means', 'hist', 'scatter']
export const ERROR_BARS = ['se', 'ci']
export const BANDS = ['delta', 'theta', 'alpha', 'beta', 'gamma']
export const ALL_BANDS = '__all'
export const MAX_EXCLUDE_BUFFER = 30
export const MAX_STEPS = 40
export const PREVIEW_ROWS = 8

const EMPTY_BLOCKS = {
  source: {
    kind: 'answers', event: '', group: '', page_group: '', stream_type: 'HeartRate', channel: 0, band: 'alpha', relative: true,
    addon: '', settings: {}, files: [], data: null, read_at: '', practice: 'answers', sample: false, table: '', run: null,
    condition_question: '', exclude: '', exclude_buffer: 1
  },
  addon: { addon: '', settings: {} },
  filter: { column: '', op: 'eq', value: '' },
  columns: { keep: [], rename: {} },
  compute: {
    kind: 'mean', columns: [], name: '', low: 1, high: 5, min_valid: '', by: [], direction: 'desc', condition: '',
    reference: '', mode: 'difference', cuts: '', map: ''
  },
  reshape: { kind: 'wide', by: [], names: '', value: '', columns: [] },
  join: {
    kind: 'answers', event: '', group: '', page_group: '', stream_type: 'HeartRate', channel: 0, band: 'alpha', relative: true,
    on: [], how: 'left', take: [], recipe: '', practice: 'pulse'
  },
  test: { kind: 'welch', value: '', group: '', a: '', b: '', first: '', second: '', mu: 0, columns: [] },
  summarize: { by: [], value: '', count: false, with: '' },
  sort: { column: '', direction: 'asc' },
  chart: { kind: 'bar', x: '', y: '', series: '', error: 'se', bins: '' }
}

let counter = 0

export function stepId () {
  counter += 1
  return `s${Date.now().toString(36)}${counter.toString(36)}${Math.floor(Math.random() * 1296).toString(36)}`
}

export function newStep (type) {
  return { id: stepId(), type, ...structuredClone(EMPTY_BLOCKS[type] || {}) }
}

export function withIds (steps) {
  return (Array.isArray(steps) ? steps : []).map(step => (step && step.id ? step : { ...step, id: stepId() }))
}
