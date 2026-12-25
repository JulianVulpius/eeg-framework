<template>
  <div class="step-result">
    <p v-if="waiting === 'loading'" class="loading-state m-0">{{ $t('builder.loading_source') }}</p>
    <p v-else-if="waiting === 'error'" class="error-text m-0" role="alert">{{ data.error.value }}</p>
    <p v-else-if="waiting" class="hint-text m-0">{{ $t(waiting) }}</p>
    <p v-else-if="result.pending" class="loading-state m-0" data-testid="builder-pending">
      {{ $t(step.type === 'join' ? 'builder.join.loading' : 'builder.addons.running') }}
    </p>
    <p v-else-if="result.error" class="error-text m-0" role="alert" data-testid="builder-error">
      <AppIcon name="alert" /> {{ texts.errorText(result.error) }}
    </p>
    <p v-else-if="result.skipped" class="hint-text m-0">{{ $t('builder.skipped') }}</p>
    <template v-else-if="result.table">
      <div v-if="addonChart" data-testid="builder-addon-chart">
        <p v-if="addonChart.title" class="addon-chart-title">{{ addonChart.title }}</p>
        <BuilderChart :chart="addonChart" :kind="addonChart.kind" :label="addonChart.title || builder.titleOf(step)" :yTitle="addonChart.yTitle"
                      :xTitle="addonChart.xTitle" />
      </div>
      <AddonPictures v-if="pictures.length" :pictures="pictures" />
      <TestResult v-if="result.test" />
      <ChartResult v-else-if="result.chart" />
      <BuilderTable v-else :table="result.table" />
      <ul v-if="warnings.length" class="hint-text warnings">
        <li v-for="warning in warnings" :key="warning">{{ warning }}</li>
      </ul>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AddonPictures from '@/components/domain/addons/AddonPictures.vue'
import BuilderChart from '@/components/domain/analysis/BuilderChart.vue'
import BuilderTable from '@/components/domain/analysis/BuilderTable.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useBlock, useBuilder } from '@/composables/analysis/context'
import ChartResult from './ChartResult.vue'
import TestResult from './TestResult.vue'

const MAX_WARNINGS = 5

const builder = useBuilder()
const { data, texts } = builder
const { step, index, result } = useBlock()

const waiting = computed(() => {
  if (index.value > 0) return ''
  if (['loading', 'error'].includes(data.state.value)) return data.state.value
  if (step.kind === 'practice') return ''
  if (step.kind === 'addon') return step.data ? '' : 'builder.addons.read_hint'
  if (step.kind === 'recording') return step.data ? '' : 'builder.recording.hint'
  return step.event ? '' : 'builder.choose_study'
})
const addonChart = computed(() => builder.addonChartOf(index.value))
const pictures = computed(() => builder.picturesOf(index.value))
const warnings = computed(() => builder.warningsOf(index.value).slice(0, MAX_WARNINGS).map(texts.warningText))
</script>

<style scoped>
.step-result { margin-top: var(--space-3); border-top: 1px dashed var(--border); padding-top: var(--space-2); }
.warnings { margin: var(--space-2) 0 0; padding-left: var(--space-4); }
.addon-chart-title { margin: var(--space-3) 0 0; font-weight: 600; }
.step-result :deep(.chart-table summary) { cursor: pointer; color: var(--text-muted); margin-top: var(--space-2); }
</style>
