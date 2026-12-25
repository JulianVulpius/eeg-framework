<template>
  <div class="step-body form-columns">
    <ColumnSelect :id="`f-col-${step.id}`" v-model="step.column" class="flex-2" :label="$t('builder.filter.column')" :columns="columns" />
    <div class="form-group">
      <label :for="`f-op-${step.id}`">{{ $t('builder.filter.op') }}</label>
      <select :id="`f-op-${step.id}`" v-model="step.op" class="form-control">
        <option v-for="entry in FILTER_OPS" :key="entry" :value="entry">{{ $t(`builder.filter.ops.${entry}`) }}</option>
      </select>
    </div>
    <div v-if="!WITHOUT_VALUE.includes(step.op)" class="form-group">
      <label :for="`f-val-${step.id}`">{{ $t('builder.filter.value') }}</label>
      <input :id="`f-val-${step.id}`" v-model="step.value" class="form-control" :list="`f-vals-${step.id}`" />
      <datalist :id="`f-vals-${step.id}`">
        <option v-for="value in valuesOf(step.column)" :key="value" :value="value" />
      </datalist>
    </div>
    <p v-if="step.op === 'inlier'" class="hint-text m-0 full-width">{{ $t('builder.filter.inlier_note') }}</p>
  </div>
</template>

<script setup>
import { useBlock } from '@/composables/builder/context'
import { FILTER_OPS } from '@/utils/analysisBuilder'
import ColumnSelect from './ColumnSelect.vue'

const WITHOUT_VALUE = ['empty', 'filled', 'inlier']
const { step, columns, valuesOf } = useBlock()
</script>
