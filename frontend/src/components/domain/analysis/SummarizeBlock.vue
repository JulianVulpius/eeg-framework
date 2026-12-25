<template>
  <div class="step-body">
    <div class="form-columns">
      <div class="form-group flex-2">
        <label :for="`s-val-${step.id}`">{{ $t('builder.summarize.value') }}</label>
        <select :id="`s-val-${step.id}`" :value="step.count ? COUNT : step.value" class="form-control" data-tour="builder-value"
                data-testid="builder-value" @change="setValue($event.target.value)">
          <option value="">{{ $t('actions.select') }}</option>
          <option :value="COUNT">{{ $t('builder.summarize.count_only') }}</option>
          <option v-for="column in numberColumns" :key="column.key" :value="column.key">{{ texts.columnLabel(column) }}</option>
        </select>
      </div>
      <ColumnSelect v-if="step.value && !step.count" :id="`s-with-${step.id}`" v-model="step.with" class="flex-2"
                    :label="$t('builder.summarize.with')" empty="builder.chart.none" testId="builder-with"
                    :columns="numberColumns.filter(column => column.key !== step.value)" />
    </div>
    <ColumnChecks v-model="step.by" :label="$t('builder.summarize.by')" :columns="columns" :max="3" />
    <p class="hint-text m-0">{{ $t(step.with && step.value ? 'builder.summarize.note_with' : 'builder.summarize.note') }}</p>
  </div>
</template>

<script setup>
import { useBlock, useBuilder } from '@/composables/analysis/context'
import ColumnChecks from './ColumnChecks.vue'
import ColumnSelect from './ColumnSelect.vue'

const COUNT = '__count'
const { texts } = useBuilder()
const { step, columns, numberColumns } = useBlock()

const setValue = (value) => {
  step.count = value === COUNT
  step.value = step.count ? '' : value
  if (!step.value || step.with === step.value) step.with = ''
}
</script>
