<template>
  <div class="step-body">
    <div class="form-columns">
      <div class="form-group">
        <label :for="`g-kind-${step.id}`">{{ $t('builder.chart.kind') }}</label>
        <select :id="`g-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-chart-kind">
          <option v-for="kind in CHART_KINDS" :key="kind" :value="kind">{{ $t(`builder.chart.kinds.${kind}`) }}</option>
        </select>
      </div>
      <ColumnSelect v-if="step.kind !== 'hist'" :id="`g-x-${step.id}`" v-model="step.x" class="flex-2" testId="builder-chart-x"
                    :label="$t(step.kind === 'scatter' ? 'builder.chart.x_scatter' : 'builder.chart.x')"
                    :columns="step.kind === 'scatter' ? numberColumns : columns" />
      <ColumnSelect :id="`g-y-${step.id}`" v-model="step.y" class="flex-2" testId="builder-chart-y" :columns="numberColumns"
                    :label="$t(step.kind === 'hist' ? 'builder.chart.y_hist' : 'builder.chart.y')" />
      <ColumnSelect v-if="step.kind !== 'hist'" :id="`g-s-${step.id}`" v-model="step.series" class="flex-2" empty="builder.chart.none"
                    :label="$t('builder.chart.series')" :columns="columns" />
      <div v-if="step.kind === 'means'" class="form-group flex-2">
        <label :for="`g-e-${step.id}`">{{ $t('builder.chart.error') }}</label>
        <select :id="`g-e-${step.id}`" v-model="step.error" class="form-control" data-testid="builder-chart-error">
          <option v-for="kind in ERROR_BARS" :key="kind" :value="kind">{{ $t(`builder.chart.errors.${kind}`) }}</option>
        </select>
      </div>
      <div v-if="step.kind === 'hist'" class="form-group">
        <label :for="`g-b-${step.id}`">{{ $t('builder.chart.bins') }}</label>
        <input :id="`g-b-${step.id}`" v-model="step.bins" type="number" min="2" max="50" class="form-control"
               :placeholder="$t('builder.chart.bins_auto')" />
      </div>
    </div>
    <p class="hint-text m-0">{{ $t(te(`builder.chart.note_${step.kind}`) ? `builder.chart.note_${step.kind}` : 'builder.chart.note') }}</p>
  </div>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import { useBlock } from '@/composables/builder/context'
import { CHART_KINDS, ERROR_BARS } from '@/utils/analysisBuilder'
import ColumnSelect from './ColumnSelect.vue'

const { te } = useI18n()
const { step, columns, numberColumns } = useBlock()
</script>
