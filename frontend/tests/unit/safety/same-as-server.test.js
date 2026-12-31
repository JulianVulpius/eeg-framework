import fs from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { MODULE_IDS } from '@/utils/accounts/modules'
import { PREFERENCE_CHOICES } from '@/utils/accounts/preferences'
import { BLOCK_TYPES } from '@/utils/analysis'
import { SLIDER_FROM_POINTS } from '@/utils/forms/metadataValues'
import { QUESTION_TYPES } from '@/utils/forms/questionTypes'
import { LAB_GUIDE_MAX } from '@/utils/help/guides'
import { COMPONENT_KINDS } from '@/utils/studies/componentKinds'
import { STANDARD_TYPE_NAMES } from '@/utils/studies/componentTypes'
import { TEMPLATE_PLACES } from '@/utils/studies/templates'
import { RANGES } from '@/utils/system/systemSettings'
import { BACKEND, locale, read, serverValue, walk } from '../support.js'

const LANGUAGES = ['de', 'en']
const sorted = (list) => [...list].sort()

describe('the web app and the server mean the same', () => {
  it('the areas a lab can hide', () => {
    expect(serverValue('models/system_settings.py', 'OPTIONAL_MODULES')).toEqual(MODULE_IDS)
  })

  it('the choices of the personal settings', () => {
    expect(serverValue('preferences.py', 'CHOICES')).toEqual(PREFERENCE_CHOICES)
  })

  it('the limits of names and passwords', () => {
    expect(RANGES).toMatchObject(serverValue('password_policy.py', 'LIMITS'))
  })

  it('the blocks of the analysis builder', () => {
    expect(sorted(serverValue('views/analysis_builder.py', 'STEP_TYPES'))).toEqual(sorted(['source', 'addon', ...BLOCK_TYPES]))
  })

  it('the length of a guide of the lab', () => {
    expect(serverValue('views/lab_guides.py', 'MAX_TEXT')).toBe(LAB_GUIDE_MAX)
  })

  it('the types of a question, also in the questionnaire for at home', () => {
    const [, listed] = read('backend/eeg_api/models/metadata.py').match(/class DataType\(.*\n([\s\S]*?)\n\n/)
    const types = [...listed.matchAll(/^ {8}([A-Z_]+) = '\1',/gm)].map(match => match[1])
    expect(sorted(QUESTION_TYPES.map(type => type.id))).toEqual(sorted(types))
    const atHome = read('backend/eeg_api/resources/questionnaire.html')
    expect(types.filter(type => !atHome.includes(`'${type}'`))).toEqual([])
  })

  it('from how many points on a scale is a slider, also in the questionnaire for at home', () => {
    expect(read('backend/eeg_api/resources/questionnaire.html')).toContain(`var SLIDER_FROM_POINTS = ${SLIDER_FROM_POINTS}`)
  })

  it('every kind of template has its place', () => {
    const source = read('backend/eeg_api/services/studies/templates.py')
    const packs = [...source.slice(source.indexOf('\nPACKS = {'), source.indexOf('\n}', source.indexOf('\nPACKS = {')))
      .matchAll(/^ {4}'([a-z_]+)': \('([a-z]+)'/gm)]
    const kinds = Object.values(TEMPLATE_PLACES).flatMap(place => place.kinds)
    expect(packs.length).toBeGreaterThan(5)
    expect(packs.filter(([, , kind]) => !kinds.includes(kind))).toEqual([])
    for (const language of LANGUAGES) {
      const texts = locale(language).templates.packs
      expect(packs.map(([, id]) => id).filter(id => !texts[id]?.title || !texts[id]?.text), language).toEqual([])
    }
  })

  it('every ready experiment has its texts', () => {
    const source = read('backend/eeg_api/services/studies/templates.py')
    const ids = [...source.slice(source.indexOf('\nEXPERIMENTS = {')).matchAll(/^ {4}'([a-z_]+)': \{$/gm)].map(match => match[1])
    expect(ids).toEqual(['alpha_eyes', 'stimuli_compare'])
    for (const language of LANGUAGES) expect(sorted(Object.keys(locale(language).templates.experiments)), language).toEqual(sorted(ids))
  })

  it('every kind of component, under the name its migration gives it', () => {
    const folder = path.join(BACKEND, 'eeg_api', 'migrations')
    const sources = fs.readdirSync(folder).filter(name => name.endsWith('.py')).map(name => read(path.join(folder, name))).join('\n')
    expect(sorted(COMPONENT_KINDS.map(kind => kind.id))).toEqual(sorted(Object.keys(STANDARD_TYPE_NAMES)))
    for (const [identifier, name] of Object.entries(STANDARD_TYPE_NAMES)) {
      const listed = new RegExp(`\\('${identifier}', '${name}',`).test(sources)
      const single = new RegExp(`name, n = '${name}', 2[\\s\\S]{0,300}identifier='${identifier}'`).test(sources)
      expect(listed || single, `${identifier} is not called “${name}” in any migration`).toBe(true)
    }
  })

  it('every kind of record a delete preview explains has a name', () => {
    const source = read('backend/eeg_api/services/studies/deletion.py')
    const listed = source.slice(source.indexOf('RESEARCH_DATA_MODELS = {'), source.indexOf('}', source.indexOf('RESEARCH_DATA_MODELS = {')))
    const kinds = [...source.matchAll(/^ {4}'([a-z]+)': /gm), ...listed.matchAll(/'([a-z]+)'/g)].map(match => match[1])
    expect(kinds.length).toBeGreaterThan(20)
    for (const language of LANGUAGES) expect(kinds.filter(kind => !locale(language).delete_preview.models[kind]), language).toEqual([])
  })

  it('every problem of a backup has its text', () => {
    const sources = ['services/system/backups.py', 'views/backups.py'].map(file => read(`backend/eeg_api/${file}`)).join('\n')
    const codes = [...new Set([...sources.matchAll(/BackupError\(\s*'([a-z_]+)'/g)].map(match => match[1]))]
    expect(codes.length).toBeGreaterThanOrEqual(7)
    for (const language of LANGUAGES) expect(codes.filter(code => !locale(language).backups.problem[code]), language).toEqual([])
  })

  it('every entry of the audit log has a text for its action and its details', () => {
    const files = walk(path.join(BACKEND, 'eeg_api'), ['.py']).filter(file => !/[\\/](tests|migrations)[\\/]/.test(file))
    const sources = files.map(read).join('\n')
    const unique = (list) => [...new Set(list)]
    const actions = unique([...sources.matchAll(/log_action\((?:getattr\([^)]*\)|[^,()]+),\s*'(\w+)'/g)].map(match => match[1]))
    const details = [...sources.matchAll(/details=(\{(?:[^{}]|\{[^{}]*\})*\})/g)].map(match => match[1]).join('\n')
    const keys = unique([...details.matchAll(/'(\w+)':/g)].map(match => match[1]))
    expect(actions.length).toBeGreaterThan(30)
    expect(keys.length).toBeGreaterThan(30)
    for (const language of LANGUAGES) {
      const texts = locale(language).audit
      expect(actions.filter(action => !texts.actions[action]), language).toEqual([])
      expect(keys.filter(key => !texts.keys[key]), language).toEqual([])
    }
  })
})

describe('tidying up the learning path', () => {
  it('removes the names the tours suggest', () => {
    const [german, english] = serverValue('services/studies/learning.py', 'PREFIXES')
    const steps = (language, tour) => locale(language).tour[tour].steps.fill.body.toLowerCase()
    expect(steps('de', 'build_form')).toContain(`„${german}: müdigkeit“`)
    expect(steps('en', 'build_form')).toContain(`“${english}: tiredness”`)
    expect(steps('de', 'build_subjects')).toContain(`„${serverValue('services/studies/learning.py', 'SUBJECT_PREFIX').toLowerCase()}001“`)
  })

  it('has a word for every kind the server counts', () => {
    const source = read('backend/eeg_api/services/studies/learning.py')
    const counted = source.slice(source.indexOf('def entries('), source.indexOf('def _kept_back('))
    const kinds = [...new Set([...counted.matchAll(/^ {8}'([a-z_]+)':/gm)].map(match => match[1]))]
    expect(kinds.length).toBeGreaterThan(15)
    for (const language of LANGUAGES) expect(kinds.filter(kind => !locale(language).tour.learning_kinds[kind]), language).toEqual([])
  })
})
