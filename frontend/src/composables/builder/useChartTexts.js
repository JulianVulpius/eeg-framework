import { useI18n } from 'vue-i18n'
import { boxTable, meansTable, scatterTable } from '@/utils/analysisBuilder'

const NUMBERS = { box: boxTable, means: meansTable, scatter: scatterTable }

export function useChartTexts () {
  const { t } = useI18n()

  const labelOf = (chart, step, titleOf) => {
    if (chart.kind === 'hist') return `${t('builder.chart.kinds.hist')}: ${titleOf(step.y)}`
    const isBox = chart.kind === 'box' || chart.kind === 'means'
    const name = t(isBox ? `builder.chart.kinds.${chart.kind}` : 'builder.blocks.chart.title')
    return `${name}: ${titleOf(step.y)} / ${titleOf(step.x)}`
  }

  const numbersOf = (chart, step, titleOf) => (
    NUMBERS[chart.kind]?.(chart, { x: titleOf(step.x), series: titleOf(step.series), all: t('builder.chart.all') }) || null)

  return { labelOf, numbersOf }
}
