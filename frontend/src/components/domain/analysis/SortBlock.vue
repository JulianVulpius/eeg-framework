<template>
  <div class="step-body form-columns">
    <ColumnSelect :id="`o-col-${step.id}`" v-model="step.column" class="flex-2" :label="$t('builder.sort.column')" :columns="columns" />
    <div class="form-group">
      <label :for="`o-dir-${step.id}`">{{ $t('builder.sort.direction') }}</label>
      <select :id="`o-dir-${step.id}`" v-model="step.direction" class="form-control">
        <option value="asc">{{ $t('builder.sort.asc') }}</option>
        <option value="desc">{{ $t('builder.sort.desc') }}</option>
      </select>
    </div>
  </div>
</template>

<script setup>
import { useBlock } from '@/composables/analysis/context'
import ColumnSelect from './ColumnSelect.vue'

const { step, columns } = useBlock()
</script>
