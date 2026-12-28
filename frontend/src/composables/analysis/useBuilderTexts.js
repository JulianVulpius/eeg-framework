import { useI18n } from 'vue-i18n'
import { WRONG_P, columnLabel as labelOfColumn } from '@/utils/analysis'
import { practiceTable } from '@/utils/analysis/analysisExamples'

const MAX_HINTS = 5

export function useBuilderTexts () {
  const { t, te } = useI18n()

  const columnLabel = (column) => labelOfColumn(column, t, te)

  const errorText = ({ code, params = {} }) => {
    if (!te(`builder.errors.${code}`)) return code
    const known = [`builder.stats.${params.key}`, `builder.columns.${params.key}`].find(key => params.key && te(key))
    return t(`builder.errors.${code}`, known ? { ...params, key: t(known) } : params)
  }

  const warningText = (warning) => {
    if (typeof warning === 'string') return warning
    return te(`builder.warnings.${warning.code}`) ? t(`builder.warnings.${warning.code}`, warning.params || {}) : warning.code
  }

  const hintsOf = (warnings) => warnings.slice(0, MAX_HINTS)
    .map(warning => ({ text: warningText(warning), isWrongP: WRONG_P.includes(warning.code) }))

  const practiceWords = () => ({
    groups: [t('builder.practice.groups.a'), t('builder.practice.groups.b')],
    eyes: [t('builder.practice.eyes.open'), t('builder.practice.eyes.closed')],
    rest: t('builder.practice.rest'),
    songs: ['A', 'B', 'C', 'D', 'E'].map(letter => t('builder.practice.song', { letter })),
    demoGroups: ['a', 'b', 'c'].map(key => t(`builder.practice.demo_groups.${key}`)),
    conditions: ['rest', 'task', 'recovery'].map(key => t(`builder.practice.conditions.${key}`)),
    sexes: [t('builder.practice.sexes.w'), t('builder.practice.sexes.m')],
    yesNo: [t('builder.practice.yes'), t('builder.practice.no')]
  })
  const practice = (name) => practiceTable(name, practiceWords())

  return { columnLabel, errorText, hintsOf, practice, practiceWords }
}
