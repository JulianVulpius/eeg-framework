import { describe, expect, it } from 'vitest'
import { ADDON_TASKS } from '@/addons/tasks'
import { categoryPages } from '@/config/menuConfig'
import { MODULE_IDS } from '@/utils/accounts/modules'
import { ALL_AREAS, areaKey, AREAS, STUDY_AREAS } from '@/utils/accounts/permissions'
import { PREFERENCE_CHOICES, PREFERENCE_VALUE_LABELS } from '@/utils/accounts/preferences'
import {
  BLOCK_TYPES, CHART_KINDS, COMPUTE_KINDS, ERROR_BARS, FILTER_OPS, JOIN_KINDS, RESHAPE_KINDS, SOURCE_KINDS, TEST_KINDS
} from '@/utils/analysis'
import { TEMPLATES } from '@/utils/analysis/analysisExamples'
import { GUIDES, guideKey } from '@/utils/help/guides'
import { categoryInfoKey, categoryUse } from '@/utils/studies/categoryInfo'
import { STEP_KEYS } from '@/utils/studies/roadmap'
import { builderErrors } from '../builderErrors'
import { locale, lookup, report } from '../support.js'

const each = (choices, ...keys) => choices.flatMap(choice => keys.map(key => key.replace('*', choice)))
const categories = categoryPages.map(page => page.route.replace('/categories/', ''))

const WANTED = {
  'areas and rights': [...each(ALL_AREAS.map(areaKey), 'auth.areas.*'), ...each(AREAS.map(areaKey), 'auth.area_desc.*'),
    ...each(STUDY_AREAS.map(areaKey), 'study_roles.area_desc.*'), ...each(MODULE_IDS, 'modules.items.*.title', 'modules.items.*.text')],
  'personal settings': Object.entries(PREFERENCE_CHOICES).flatMap(([key, values]) =>
    [`prefs.${key}`, ...each(values, `prefs.${PREFERENCE_VALUE_LABELS[key]}.*`)]),
  'blocks of the analysis builder': [...each(BLOCK_TYPES, 'builder.blocks.*.title', 'builder.blocks.*.desc'),
    ...each(SOURCE_KINDS, 'builder.source.kinds.*', 'builder.source.kinds_help.*'), ...each(FILTER_OPS, 'builder.filter.ops.*'),
    ...each(COMPUTE_KINDS, 'builder.compute.kinds.*'), ...each(COMPUTE_KINDS.slice(5), 'builder.compute.notes.*'),
    ...each(RESHAPE_KINDS, 'builder.reshape.kinds.*', 'builder.reshape.notes.*')],
  'charts and tests of the analysis builder': [...each(CHART_KINDS, 'builder.chart.kinds.*'),
    ...each(ERROR_BARS, 'builder.chart.errors.*', 'builder.chart.means_title.*', 'builder.chart.means_numbers.*'),
    ...each(TEST_KINDS, 'builder.test.kinds.*', 'builder.test.notes.*', 'builder.test.sentence.*'),
    ...each(['yes', 'no', 'anova_yes', 'anova_no', 'chi2_yes', 'chi2_no', 'one_yes', 'one_no'], 'builder.test.verdict.*'),
    ...each(['tiny', 'small', 'medium', 'large'], 'builder.test.size.*', 'builder.test.size_r.*', 'builder.test.size_eta.*'),
    ...each(['excellent', 'good', 'acceptable', 'questionable', 'poor'], 'builder.test.alpha.*')],
  'problems of the analysis builder': each(builderErrors(), 'builder.errors.*'),
  'templates, tasks and guides': [...each(TEMPLATES.map(entry => entry.id), 'builder.templates.*.title', 'builder.templates.*.desc'),
    ...each(ADDON_TASKS.map(task => task.key), 'templates.tasks.*.title', 'templates.tasks.*.text'),
    ...each(ADDON_TASKS.map(task => task.kind), 'templates.task_kinds.*'), ...each(GUIDES.map(guide => guideKey(guide.id)), 'guides.items.*.text', 'guides.items.*.for')],
  'problems of a guide': each(['title_missing', 'text_missing', 'too_long'], 'guides.lab.problems.*'),
  'the signpost': [...each(STEP_KEYS, 'roadmap.*.title', 'roadmap.*.text'), ...each(['done', 'next', 'open', 'optional', 'ready'], 'roadmap.state.*')],
  'lists of categories': categories.flatMap(kind => [categoryInfoKey(kind), categoryUse(kind).labelKey].filter(Boolean)),
  'failed requests': each(['load_failed', 'save_failed', 'delete_failed', 'server_unreachable', 'timeout', 'server_error', 'not_found', 'too_large'], 'errors.*')
}

describe('every choice of a list has its text in both languages', () => {
  it.each(Object.entries(WANTED))('%s', (_name, keys) => {
    expect(keys.length).toBeGreaterThan(2)
    const missing = ['de', 'en'].flatMap(language => {
      const texts = locale(language)
      return keys.filter(key => typeof lookup(texts, key) !== 'string').map(key => `${language}: ${key}`)
    })
    expect(missing, report(missing, 'These texts are missing:', 'Add them in de.json and en.json.')).toEqual([])
  })

  it('the second table of a join names its kinds', () => {
    expect(JOIN_KINDS.filter(kind => kind !== 'analysis' && !SOURCE_KINDS.includes(kind))).toEqual([])
  })
})
