<template>
  <p v-if="isEmpty" class="hint-text m-0">{{ $t('builder.no_rows') }}</p>
  <BuilderBoxplot v-else-if="hasBoxes" :chart="chart" :label="label" :yTitle="titleOf(step.y)" :xTitle="titleOf(step.x)" />
  <BuilderChart v-else :chart="chart" :kind="step.kind" :label="label" :yTitle="isHistogram ? $t('builder.stats.count') : titleOf(step.y)"
                :xTitle="titleOf(isHistogram ? step.y : step.x)" />
  <details class="chart-table" :open="Boolean(numbers)">
    <summary>{{ $t(summary) }}</summary>
    <BuilderTable v-if="numbers" :table="numbers" :count="false" />
    <BuilderTable v-else :table="result.table" />
  </details>
</template>

<script setup>
import { computed } from 'vue'
import BuilderBoxplot from '@/components/domain/analysis/BuilderBoxplot.vue'
import BuilderChart from '@/components/domain/analysis/BuilderChart.vue'
import BuilderTable from '@/components/domain/analysis/BuilderTable.vue'
import { useBlock } from '@/composables/analysis/context'
import { useChartTexts } from '@/composables/analysis/useChartTexts'

const { step, result, titleOf } = useBlock()
const charts = useChartTexts()
const chart = computed(() => result.value.chart)
const label = computed(() => charts.labelOf(chart.value, step, titleOf))
const numbers = computed(() => charts.numbersOf(chart.value, step, titleOf))
const hasBoxes = computed(() => ['box', 'means'].includes(chart.value.kind))
const isHistogram = computed(() => chart.value.kind === 'hist')
const isEmpty = computed(() => {
  const { kind, boxes, datasets, n } = chart.value
  return { box: !boxes?.length, means: !boxes?.length, hist: !n, scatter: !datasets?.length }[kind] || false
})
const summary = computed(() => ({
  box: 'builder.chart.box_numbers', means: `builder.chart.means_numbers.${chart.value.error}`, scatter: 'builder.chart.scatter_numbers'
}[chart.value.kind] || 'builder.show_table'))
</script>
