import { PRACTICE_TABLES, newStep, stepId, wideKey } from '@/utils/analysisBuilder'

const PRACTICE = {
  stress_before: [7, 5, 5, 6, 5, 5, 6, 5, 7, 4, 7, 5, 5, 4, 6, 6, 6, 5, 6, 9],
  stress_after: [5, 2, 4, 4, 3, 3, 3, 1, 4, 2, 6, 5, 6, 3, 7, 7, 7, 6, 7, 10],
  tired: [4, 4, 4, 4, 4, 1, 2, 3, 4, 1, 4, 3, 3, 3, 4, 2, 4, 3, 2, 3],
  pulse_rest: [68.0, 74.3, 72.4, 72.3, 77.7, 60.8, 64.2, 60.1, 67.4, 74.0, 67.9, 71.0, 56.5, 68.9, 62.6, 78.7, 73.3, 73.7, 67.7, 71.7],
  pulse_task: [74.5, 74.3, 78.3, 73.6, 75.1, 60.1, 67.4, 59.5, 66.7, 68.3, 74.9, 76.4, 64.4, 72.9, 76.2, 89.3, 85.2, 78.4, 74.1, 88.4]
}
const PRACTICE_COLUMNS = { answers: ['stress_before', 'stress_after', 'tired'], pulse: ['pulse_rest', 'pulse_task'] }

const REST_ALPHA = [[0.17, 0.184, 0.25, 0.275], [0.184, 0.201, 0.279, 0.31], [0.134, 0.137, 0.223, 0.241], [0.233, 0.233, 0.308, 0.313],
  [0.215, 0.205, 0.187, 0.215], [0.187, 0.188, 0.339, 0.303], [0.21, 0.217, 0.291, 0.281], [0.193, 0.213, 0.213, 0.218],
  [0.177, 0.184, 0.267, 0.245], [0.17, 0.17, 0.178, 0.173], [0.204, 0.231, 0.294, 0.304], [0.193, 0.21, 0.278, 0.291]]
const STIMULI = [
  [0.31, [4, 7, 3, 0.3], [0, 9, 1, 0.326], [3, 3, 5, 0.292], [2, 6, 4, 0.303], [1, 7, 2, 0.321]],
  [0.186, [1, 8, 1, 0.207], [0, 1, 5, 0.164], [2, 6, 2, 0.187], [4, 8, 3, 0.17], [3, 5, 4, 0.168]],
  [0.206, [1, 6, 3, 0.207], [4, 7, 2, 0.227], [0, 4, 4, 0.179], [3, 4, 5, 0.189], [2, 9, 1, 0.218]],
  [0.238, [4, 5, 4, 0.222], [1, 8, 2, 0.243], [3, 7, 3, 0.222], [2, 10, 1, 0.244], [0, 2, 5, 0.237]],
  [0.202, [3, 10, 1, 0.226], [0, 4, 5, 0.191], [4, 6, 2, 0.22], [1, 5, 3, 0.204], [2, 3, 4, 0.188]],
  [0.228, [1, 7, 3, 0.234], [3, 3, 5, 0.239], [2, 6, 2, 0.239], [4, 3, 4, 0.229], [0, 8, 1, 0.244]],
  [0.252, [1, 8, 2, 0.241], [2, 6, 3, 0.263], [3, 4, 4, 0.245], [4, 4, 5, 0.245], [0, 10, 1, 0.252]],
  [0.263, [0, 8, 2, 0.266], [1, 10, 1, 0.265], [3, 3, 3, 0.265], [4, 3, 5, 0.26], [2, 4, 4, 0.267]],
  [0.223, [2, 8, 2, 0.227], [0, 6, 3, 0.23], [3, 5, 4, 0.231], [1, 9, 1, 0.214], [4, 3, 5, 0.229]],
  [0.255, [4, 9, 1, 0.238], [0, 2, 5, 0.254], [1, 6, 3, 0.246], [2, 8, 2, 0.236], [3, 4, 4, 0.256]]
]
const DEMO = {
  sex: 'wmmwmmmwmwmwwmwmmwwmwmwwwmwmmm',
  coffee: 'njnnjjjjjnjnjjjjjnnjnjjjnnnjjn',
  age: [25, 28, 21, 25, 29, 30, 31, 21, 28, 21, 31, 27, 19, 22, 30, 34, null, 20, 31, 22, 32, 29, 34, 30, 30, 25, 24, 19, 29, 28],
  q1: [5, 4, 4, 5, 3, 4, 3, 3, 4, 3, 5, 4, 5, 5, 4, 5, 3, 4, 4, 3, 3, 3, 4, 1, 4, 4, 3, 3, 3, 3],
  q2: [5, 4, 5, 4, 3, 4, 4, 4, 3, 3, 3, 3, 4, 3, 3, 4, 3, 3, 5, 4, 1, 4, 3, 2, 4, 4, 3, 3, 3, 2],
  q3: [1, 2, 1, 1, 3, 2, 3, 2, 2, 4, 3, 2, 2, 3, 3, 2, 2, 3, 3, 3, 5, 1, 2, 3, 3, 1, 4, 2, 4, 3],
  q4: [5, 4, 5, 4, 4, 4, 4, null, 4, 3, 4, 3, 4, 4, 5, 3, 4, 3, 4, 4, 2, 4, 3, 3, 3, 3, 3, 3, 3, 3],
  q5: [4, 3, 5, 5, 4, 4, 4, 4, 5, 3, 3, 4, 3, 4, 3, 3, 4, 4, 4, 3, 1, 3, 4, 2, 4, 4, 3, 3, 3, 3],
  sleep: [
    8.0, 7.1, 8.6, 7.3, 7.0, 7.3, 7.6, 7.1, 6.6, 7.6, 6.8, 8.4, 7.1, 7.2, 7.4, 6.8, 6.9, 6.5, 7.1, 6.2, 6.5, 7.5, 5.7, 5.6,
    8.0, 6.5, 6.3, 6.1, 5.6, 6.2
  ],
  heart_rate: [
    [67.1, 72.1, 72.2], [60.9, 71.2, 63.0], [61.2, 68.6, 65.0], [72.0, 75.5, 77.5], [64.0, 68.0, 65.9], [72.5, 83.1, 75.6],
    [63.6, 70.4, 67.7], [69.1, 75.3, 74.0], [73.6, 82.1, 76.8], [75.2, 79.9, 76.9], [70.1, 77.2, 71.4], [72.1, 82.8, 74.9],
    [64.9, 75.2, 68.3], [75.1, 83.6, 82.8], [65.2, 80.3, 69.6], [69.7, 82.1, 71.9], [62.7, 67.1, 68.9], [60.1, 69.2, 61.2],
    [74.0, 79.5, 76.6], [68.3, 80.6, 73.9], [66.4, 77.9, 69.7], [76.3, 86.4, 76.3], [59.2, 69.4, 61.6], [68.4, 74.7, 74.2],
    [63.5, 73.8, 67.8], [68.8, 78.7, 75.8], [68.5, 79.4, 73.0], [70.4, 77.8, 73.5], [71.6, 81.4, 75.0], [60.8, 70.6, 63.8]
  ],
  alpha: [
    [0.287, 0.248, 0.295], [0.214, 0.146, 0.222], [0.19, 0.158, 0.165], [0.23, 0.191, 0.23], [0.163, 0.12, 0.174], [0.244, 0.183, 0.26],
    [0.179, 0.132, 0.177], [0.231, 0.186, 0.193], [0.263, 0.22, 0.251], [0.266, 0.205, 0.269], [0.182, 0.13, 0.198], [0.22, 0.164, 0.221],
    [0.286, 0.214, 0.276], [0.262, 0.205, 0.243], [0.267, 0.198, 0.282], [0.228, 0.182, 0.205], [0.193, 0.145, 0.181], [0.252, 0.188, 0.215],
    [0.258, 0.233, 0.24], [0.213, 0.162, 0.238], [0.185, 0.12, 0.158], [0.262, 0.185, 0.252], [0.244, 0.194, 0.204], [0.221, 0.159, 0.214],
    [0.193, 0.134, 0.192], [0.231, 0.187, 0.225], [0.269, 0.205, 0.266], [0.249, 0.198, 0.226], [0.198, 0.153, 0.213], [0.253, 0.229, 0.248]
  ],
  rt: [
    536, 555, 561, 509, 1480, 576, 445, 492, 479, 589, 625, 555, 507, 455, 399, 465, 485, 439, 461, 393, 505, 418, 1390, 481,
    469, 498, 559, 552, 546, 527
  ],
  errors: [4, 2, 1, 4, 2, 1, 5, 3, 0, 4, 3, 0, 3, 2, 2, 2, 1, 2, 2, 1, 3, 3, 1, 2, 1, 2, 4, 4, 3, 2]
}
const person = (i) => `P${String(i + 1).padStart(2, '0')}`

function restTable (names) {
  const eyes = names.eyes?.length === 2 ? names.eyes : ['Augen auf', 'Augen zu']
  const base = (key, type) => ({ key, label: key, labelKey: `builder.columns.${key}`, type })
  const rows = REST_ALPHA.flatMap((values, i) => [0, 2, 1, 3].map((at, section) => ({
    subject: person(i), label: eyes[at < 2 ? 0 : 1], segment: section + 1, value: values[at]
  })))
  return { columns: [base('subject', 'text'), base('label', 'text'), base('segment', 'number'), base('value', 'number')], rows }
}

function stimuliTable (names) {
  const rest = names.rest || 'Ruhe'
  const songs = names.songs?.length === 5 ? names.songs : ['Lied A', 'Lied B', 'Lied C', 'Lied D', 'Lied E']
  const own = (key, type) => ({ key, label: key, labelKey: `builder.practice.columns.${key}`, type })
  const columns = [
    { key: 'subject', label: 'subject', labelKey: 'builder.columns.subject', type: 'text' },
    own('stimulus', 'text'),
    own('position', 'number'),
    own('rating', 'number'),
    own('rank', 'number'),
    own('alpha', 'number')
  ]
  const rows = STIMULI.flatMap(([atRest, ...played], i) => [
    { subject: person(i), stimulus: rest, position: 0, rating: null, rank: null, alpha: atRest },
    ...played.map(([song, rating, rank, alpha], at) => ({ subject: person(i), stimulus: songs[song], position: at + 1, rating, rank, alpha }))
  ])
  return { columns, rows }
}

const DEMO_QUESTIONS = ['q1', 'q2', 'q3', 'q4', 'q5']

function demoTable (names) {
  const groups = names.demoGroups?.length === 3 ? names.demoGroups : ['Training', 'Entspannung', 'Kontrolle']
  const sexes = names.sexes?.length === 2 ? names.sexes : ['w', 'm']
  const yesNo = names.yesNo?.length === 2 ? names.yesNo : ['ja', 'nein']
  const base = (key, type) => ({ key, label: key, labelKey: `builder.columns.${key}`, type })
  const own = (key, type) => ({ key, label: key, labelKey: `builder.practice.columns.${key}`, type })
  const columns = [base('subject', 'text'), base('group', 'text'), own('sex', 'text'), own('age', 'number'), own('coffee', 'text'),
    ...DEMO_QUESTIONS.map(key => own(key, 'number')), own('sleep', 'number')]
  const rows = DEMO.age.map((age, i) => ({
    subject: person(i), group: groups[Math.floor(i / 10)], sex: sexes[DEMO.sex[i] === 'w' ? 0 : 1], age,
    coffee: yesNo[DEMO.coffee[i] === 'j' ? 0 : 1], ...Object.fromEntries(DEMO_QUESTIONS.map(key => [key, DEMO[key][i]])), sleep: DEMO.sleep[i]
  }))
  return { columns, rows }
}

function demoLongTable (names) {
  const conditions = names.conditions?.length === 3 ? names.conditions : ['Ruhe', 'Aufgabe', 'Erholung']
  const base = (key, type) => ({ key, label: key, labelKey: `builder.columns.${key}`, type })
  const own = (key, type) => ({ key, label: key, labelKey: `builder.practice.columns.${key}`, type })
  const columns = [base('subject', 'text'), own('condition', 'text'), own('heart_rate', 'number'), own('alpha', 'number'),
    own('rt', 'number'), own('errors', 'number')]
  const rows = DEMO.heart_rate.flatMap((rates, i) => conditions.map((condition, index) => ({
    subject: person(i), condition, heart_rate: rates[index], alpha: DEMO.alpha[i][index],
    rt: index === 1 ? DEMO.rt[i] : null, errors: index === 1 ? DEMO.errors[i] : null
  })))
  return { columns, rows }
}

export function practiceTable (name = 'answers', names = {}) {
  const which = PRACTICE_TABLES.includes(name) ? name : 'answers'
  if (which === 'rest') return restTable(names)
  if (which === 'stimuli') return stimuliTable(names)
  if (which === 'demo') return demoTable(names)
  if (which === 'demo_long') return demoLongTable(names)
  const groups = names.groups?.length === 2 ? names.groups : ['Entspannung', 'Kontrolle']
  const base = (key) => ({ key, label: key, labelKey: `builder.columns.${key}`, type: 'text' })
  const columns = [base('subject'), ...(which === 'answers' ? [base('group')] : []),
    ...PRACTICE_COLUMNS[which].map(key => ({ key, label: key, labelKey: `builder.practice.columns.${key}`, type: 'number' }))]
  const rows = PRACTICE.pulse_rest.map((unused, i) => ({
    subject: `P${String(i + 1).padStart(2, '0')}`,
    ...(which === 'answers' ? { group: groups[i < 10 ? 0 : 1] } : {}),
    ...Object.fromEntries(PRACTICE_COLUMNS[which].map(key => [key, PRACTICE[key][i]]))
  }))
  return { columns, rows }
}

const PER_PERSON_THEN_ALL = [
  { type: 'filter', column: 'label', op: 'filled', value: '' },
  { type: 'summarize', by: ['subject', 'phase', 'label'], value: 'value' },
  { type: 'summarize', by: ['phase', 'label'], value: 'mean' },
  { type: 'chart', kind: 'bar', x: 'label', y: 'mean', series: 'phase' }
]

const demoNames = (names) => ({
  groups: names.demoGroups?.length === 3 ? names.demoGroups : ['Training', 'Entspannung', 'Kontrolle'],
  conditions: names.conditions?.length === 3 ? names.conditions : ['Ruhe', 'Aufgabe', 'Erholung'],
  yesNo: names.yesNo?.length === 2 ? names.yesNo : ['ja', 'nein'],
  label: (key) => names.demoLabels?.[key] || ''
})
export const DEMO_LABELS = ['reversed', 'score', 'change', 'rise', 'ratio', 'sum', 'z', 'place', 'age_class', 'coffee01']
export const DEMO_TEMPLATES = [
  {
    id: 'demo_scale', group: 'demo', icon: 'form',
    build: (names) => {
      const { groups, label } = demoNames(names)
      const items = ['q1', 'q2', 'calc_umpolen', 'q4', 'q5']
      return [{ type: 'source', kind: 'practice', practice: 'demo' },
        { id: 'umpolen', type: 'compute', kind: 'reverse', columns: ['q3'], low: 1, high: 5, name: label('reversed') },
        { id: 'wert', type: 'compute', kind: 'mean', columns: items, min_valid: 4, name: label('score') },
        { type: 'test', kind: 'cronbach', columns: items },
        { type: 'chart', kind: 'means', x: 'group', y: 'calc_wert', series: '', error: 'ci' },
        { type: 'test', kind: 'anova', value: 'calc_wert', group: 'group' },
        { type: 'test', kind: 'welch', value: 'calc_wert', group: 'group', a: groups[0], b: groups[2] },
        { id: 'fragen', type: 'reshape', kind: 'long', columns: ['q1', 'q2', 'q3', 'q4', 'q5'] },
        { type: 'chart', kind: 'box', x: 'l_fragen_name', y: 'l_fragen_value', series: '' }]
    }
  },
  {
    id: 'demo_repeated', group: 'demo', icon: 'heart',
    build: (names) => {
      const { conditions, label } = demoNames(names)
      const rest = wideKey('breit', conditions[0])
      const task = wideKey('breit', conditions[1])
      return [{ type: 'source', kind: 'practice', practice: 'demo_long' },
        { type: 'chart', kind: 'means', x: 'condition', y: 'heart_rate', series: '', error: 'se' },
        { id: 'bezug', type: 'compute', kind: 'baseline', columns: ['heart_rate'], by: ['subject'], condition: 'condition', reference: conditions[0],
          mode: 'percent', name: label('change') },
        { type: 'chart', kind: 'line', x: 'condition', y: 'calc_bezug', series: '' },
        { id: 'breit', type: 'reshape', kind: 'wide', by: ['subject'], names: 'condition', value: 'heart_rate' },
        { type: 'test', kind: 'paired', first: task, second: rest },
        { type: 'test', kind: 'wilcoxon', first: task, second: rest },
        { id: 'anstieg', type: 'compute', kind: 'difference', columns: [task, rest], name: label('rise') },
        { id: 'verhaeltnis', type: 'compute', kind: 'ratio', columns: [task, rest], name: label('ratio') },
        { type: 'test', kind: 'onesample', value: 'calc_verhaeltnis', mu: 1 }]
    }
  },
  {
    id: 'demo_relation', group: 'demo', icon: 'chart',
    build: (names) => {
      const { label } = demoNames(names)
      return [{ type: 'source', kind: 'practice', practice: 'demo' },
        { id: 'summe', type: 'compute', kind: 'sum', columns: ['q1', 'q2', 'q4', 'q5'], name: label('sum') },
        { type: 'chart', kind: 'scatter', x: 'sleep', y: 'calc_summe', series: '' },
        { id: 'z', type: 'compute', kind: 'zscore', columns: ['sleep'], name: label('z') },
        { id: 'platz', type: 'compute', kind: 'rank', columns: ['calc_summe'], direction: 'desc', name: '' },
        { type: 'sort', column: 'calc_platz', direction: 'asc' },
        { type: 'columns', keep: ['subject', 'group', 'sleep', 'calc_summe', 'calc_z', 'calc_platz'], rename: { calc_platz: label('place') } },
        { type: 'summarize', by: ['group'], value: 'sleep', with: 'calc_summe' }]
    }
  },
  {
    id: 'demo_task', group: 'demo', icon: 'hourglass',
    build: (names) => {
      const { conditions } = demoNames(names)
      return [{ type: 'source', kind: 'practice', practice: 'demo_long' },
        { type: 'filter', column: 'condition', op: 'eq', value: conditions[1] },
        { type: 'chart', kind: 'hist', x: '', y: 'rt', series: '', bins: '' },
        { id: 'ausreisser', type: 'compute', kind: 'outlier', columns: ['rt'] },
        { type: 'filter', column: 'rt', op: 'inlier', value: '' },
        {
          id: 'person', type: 'join', kind: 'practice', practice: 'demo', on: [{ left: 'subject', right: 'subject' }],
          how: 'left', take: ['group', 'coffee']
        },
        { type: 'chart', kind: 'box', x: 'j_person_group', y: 'rt', series: '' },
        { type: 'test', kind: 'mannwhitney', value: 'rt', group: 'j_person_coffee' }]
    }
  },
  {
    id: 'demo_counts', group: 'demo', icon: 'table',
    build: (names) => {
      const { yesNo, label } = demoNames(names)
      return [{ type: 'source', kind: 'practice', practice: 'demo' },
        { id: 'alter', type: 'compute', kind: 'bins', columns: ['age'], cuts: '23 28', name: label('age_class') },
        { id: 'kaffee', type: 'compute', kind: 'recode', columns: ['coffee'], map: `${yesNo[0]} = 1; ${yesNo[1]} = 0`, name: label('coffee01') },
        { type: 'test', kind: 'chi2', first: 'sex', second: 'coffee' },
        { type: 'chart', kind: 'bar', x: 'group', y: 'calc_kaffee', series: '' },
        { type: 'summarize', by: ['calc_alter'], value: '', count: true, with: '' },
        { type: 'chart', kind: 'bar', x: 'calc_alter', y: 'n', series: '' }]
    }
  }
]

export const TEMPLATE_GROUPS = ['study', 'practice', 'demo']
export const TEMPLATES = [
  { id: 'empty', group: 'study', icon: 'plus', steps: [{ type: 'source', kind: 'answers' }] },
  {
    id: 'questions', group: 'study', icon: 'form',
    steps: [{ type: 'source', kind: 'answers' }, { type: 'summarize', by: ['group', 'page_group'], value: '', count: false },
      { type: 'chart', kind: 'bar', x: 'page_group', y: 'mean', series: 'group' }]
  },
  {
    id: 'heartrate', group: 'study', icon: 'heart',
    steps: [{ type: 'source', kind: 'heartrate', stream_type: 'HeartRate' }, ...PER_PERSON_THEN_ALL]
  },
  {
    id: 'labchart', group: 'study', icon: 'chartLine',
    steps: [{ type: 'source', kind: 'addon', example: 'labchart_text' },
      { type: 'filter', column: 'channel', op: 'eq', value: '' },
      { type: 'chart', kind: 'bar', x: 'section', y: 'max', series: 'file' }]
  },
  {
    id: 'alpha', group: 'study', icon: 'waves',
    steps: [{ type: 'source', kind: 'eeg', stream_type: 'EEG', band: 'alpha', relative: true }, ...PER_PERSON_THEN_ALL]
  },
  {
    id: 'recording', group: 'study', icon: 'puzzle',
    steps: [{ type: 'source', kind: 'recording', example: 'recording_response', sample: true },
      { type: 'chart', kind: 'bar', x: 'channel', y: 'amplitude_uv', series: 'marker' }]
  },
  {
    id: 'practice_join', group: 'practice', icon: 'cap',
    steps: [{ type: 'source', kind: 'practice', practice: 'answers' },
      { id: 'uebung', type: 'join', kind: 'practice', practice: 'pulse', on: [{ left: 'subject', right: 'subject' }], how: 'left' },
      { type: 'chart', kind: 'scatter', x: 'stress_after', y: 'j_uebung_pulse_task', series: '' },
      { type: 'chart', kind: 'box', x: 'group', y: 'j_uebung_pulse_task', series: '' },
      { type: 'test', kind: 'welch', value: '', group: 'group' }]
  },
  {
    id: 'practice_alpha', group: 'practice', icon: 'cap',
    build: (names) => [{ type: 'source', kind: 'practice', practice: 'rest' }, ...alphaSteps(names, false)]
  },
  {
    id: 'alpha_eyes', group: 'study', icon: 'eye',
    build: (names) => [{ type: 'source', kind: 'eeg', stream_type: 'EEG', band: 'alpha', relative: true },
      { type: 'filter', column: 'label', op: 'contains', value: names.eyesWord || 'Augen' }, ...alphaSteps(names, true)]
  },
  {
    id: 'practice_stimuli', group: 'practice', icon: 'cap',
    build: (names) => [{ type: 'source', kind: 'practice', practice: 'stimuli' },
      { id: 'bezug', type: 'compute', kind: 'baseline', columns: ['alpha'], by: ['subject'], condition: 'stimulus', reference: names.rest || 'Ruhe',
        mode: 'difference', name: names.delta || '' },
      { type: 'filter', column: 'stimulus', op: 'ne', value: names.rest || 'Ruhe' },
      { type: 'chart', kind: 'scatter', x: 'rating', y: 'calc_bezug', series: '' },
      { id: 'person', type: 'summarize', by: ['subject'], value: 'rating', with: 'calc_bezug' },
      { type: 'test', kind: 'onesample', value: '', mu: 0 }]
  },
  {
    id: 'stimuli_compare', group: 'study', icon: 'music',
    build: (names) => [{ type: 'source', kind: 'answers' },
      { id: 'werte', type: 'reshape', kind: 'unpack', value: '' },
      { id: 'eeg', type: 'join', kind: 'eeg', stream_type: 'EEG', band: 'alpha', relative: true, how: 'left', take: ['value'],
        on: [{ left: 'session_id', right: 'session_id' }, { left: 'u_werte_stimulus', right: 'label' }] },
      { id: 'bezug', type: 'compute', kind: 'baseline', columns: ['j_eeg_value'], by: ['subject'], condition: 'u_werte_stimulus',
        reference: names.rest || 'Ruhe', mode: 'difference', name: names.delta || '' },
      { type: 'filter', column: 'u_werte_kind', op: 'ne', value: 'rest' },
      { id: 'person', type: 'summarize', by: ['subject'], value: 'u_werte_rating', with: 'calc_bezug' },
      { type: 'test', kind: 'onesample', value: 'rho', mu: 0 }]
  },
  ...DEMO_TEMPLATES
]

function alphaSteps (names, chosen) {
  const eyes = names.eyes?.length === 2 ? names.eyes : ['Augen auf', 'Augen zu']
  return [
    { id: 'person', type: 'summarize', by: ['subject', 'label'], value: 'value' },
    { type: 'chart', kind: 'means', x: 'label', y: 'mean', series: '', error: 'ci' },
    { id: 'breit', type: 'reshape', kind: 'wide', by: ['subject'], names: 'label', value: 'mean' },
    { type: 'test', kind: 'paired', first: chosen ? wideKey('breit', eyes[0]) : '', second: chosen ? wideKey('breit', eyes[1]) : '' }
  ]
}

export function templateSteps (id, names = {}) {
  const template = TEMPLATES.find(item => item.id === id) || TEMPLATES[0]
  const steps = template.build ? template.build(names || {}) : template.steps
  return steps.map(step => ({ ...newStep(step.type), ...step, id: step.id || stepId() }))
}
