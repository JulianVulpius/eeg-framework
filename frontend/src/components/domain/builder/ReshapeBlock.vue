<template>
  <div class="step-body">
    <div class="form-columns">
      <div class="form-group flex-2">
        <label :for="`w-kind-${step.id}`">{{ $t('builder.reshape.kind') }}</label>
        <select :id="`w-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-reshape-kind">
          <option v-for="entry in RESHAPE_KINDS" :key="entry" :value="entry">{{ $t(`builder.reshape.kinds.${entry}`) }}</option>
        </select>
      </div>
      <ColumnSelect v-if="kind === 'unpack'" :id="`w-list-${step.id}`" v-model="step.value" class="flex-2" :label="$t('builder.reshape.list')"
                    :columns="listColumns" testId="builder-reshape-list" />
      <template v-if="kind === 'wide'">
        <ColumnSelect :id="`w-names-${step.id}`" v-model="step.names" class="flex-2" :label="$t('builder.reshape.names')"
                      :columns="columns" testId="builder-reshape-names" />
        <ColumnSelect :id="`w-value-${step.id}`" v-model="step.value" class="flex-2" :label="$t('builder.reshape.value')"
                      :columns="columns" testId="builder-reshape-value" />
      </template>
    </div>
    <ColumnChecks v-if="kind === 'long'" v-model="step.columns" :label="$t('builder.reshape.columns')" :columns="columns" />
    <ColumnChecks v-if="kind === 'wide'" v-model="step.by" :label="$t('builder.reshape.by')" :columns="columns" :max="4" />
    <p class="hint-text m-0">{{ $t(`builder.reshape.notes.${kind}`) }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useBlock } from '@/composables/builder/context'
import { RESHAPE_KINDS } from '@/utils/analysisBuilder'
import ColumnChecks from './ColumnChecks.vue'
import ColumnSelect from './ColumnSelect.vue'

const { step, columns, listColumns } = useBlock()
const kind = computed(() => (RESHAPE_KINDS.includes(step.kind) ? step.kind : 'wide'))
</script>
